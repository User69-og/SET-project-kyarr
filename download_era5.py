"""Download the ERA5 data needed for the multi-cyclone (generalised) model.

Pulls from the two Copernicus datasets Prof. Singh linked:
  reanalysis-era5-pressure-levels   - the atmospheric state the network reads
  reanalysis-era5-single-levels     - total precipitation, which the earlier download was missing

Four Arabian Sea storms, one common domain, one common set of pressure levels, hourly.

Before running
--------------
1. Make a free account at https://cds.climate.copernicus.eu and log in.
2. Open https://cds.climate.copernicus.eu/profile and copy the Personal Access Token.
3. Create the file  C:\\Users\\<you>\\.cdsapirc  containing exactly two lines:

       url: https://cds.climate.copernicus.eu/api
       key: <paste the token here>

   Beware of Notepad: it appends .txt unless you force it. The file must be named .cdsapirc.
4. Open BOTH dataset pages once while logged in and accept the licence at the bottom of the
   "Download data" tab. Requests fail until this is done, once per dataset.

Then:  py download_era5.py            (everything)
       py download_era5.py Kyarr-2019 (one storm)
       py download_era5.py --dry-run  (print the requests without downloading)
       py download_era5.py --status   (show what is done, queued and pending, then exit)

Use `py`, not `python`: this machine has Python 3.12 first on PATH but cdsapi is in 3.14.

Why it submits in parallel
--------------------------
The CDS queue is shared by every user in the world and is often thousands of jobs deep, so a single
request can sit for an hour before it starts. Submitting one request, waiting for it, then
submitting the next would multiply that wait by the number of requests. Instead this script keeps
up to MAX_ACTIVE requests queued at once, so they wait concurrently, and downloads each as it
finishes. Request ids are written to Dataset-2/.cds_jobs.json, so stopping the script and running
it again picks up the jobs already queued rather than submitting them a second time.

Request splitting
-----------------
The CDS rejects a request whose field count is too large ("cost limits exceeded"). A field is one
variable on one level at one time, so 7 variables x 10 levels x 8 days x 24 h = 13,440 fields,
which is over the cap. Pressure-level requests are therefore issued one variable at a time
(at most ~2,600 fields), and single-level requests carry all six variables at once. Requests are
also split by calendar month, because the form's year/month/day lists cannot express a range that
crosses a month boundary.
"""
import os, sys, json, time, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'Dataset-2')
STATE = os.path.join(OUT, '.cds_jobs.json')

# ECMWF rejects a submission with "Maximum number queued requests for this dataset has been
# reached. Please configure your scripts to request data sequentially", so only one request per
# dataset may be queued at a time. Single-level and pressure-level requests are separate datasets,
# so one of each can be in flight together.
MAX_PER_DATASET = 1

# A pressure request of 4,480 fields is accepted and one of 13,440 is rejected on cost; the exact
# cap is undocumented, so requests are kept at or below this and split across day ranges otherwise.
MAX_FIELDS = 5000
POLL = 60              # seconds between status checks

# Storm windows. Each is the window Prof. Singh used for the first download, widened by one day at
# each end so the network has input frames available before the first forecast target.
STORMS = {
    'Gonu-2007':   ('2007-06-01', '2007-06-08'),
    'Mekunu-2018': ('2018-05-21', '2018-05-28'),
    'Luban-2018':  ('2018-10-06', '2018-10-16'),
    'Kyarr-2019':  ('2019-10-23', '2019-11-01'),   # matches the IMERG window already on disk
}

# [North, West, South, East] - the order the API expects, which is NOT the order the web form shows
# its four boxes in. All four storm tracks sit inside this box.
AREA = [30, 40, 0, 90]

LEVELS = ['1000', '950', '850', '700', '600', '500', '400', '300', '200', '100']

# u, v, t and r match the WRF inputs. q and w are strong rainfall predictors the WRF files lacked;
# z is kept for storm tracking. The short name is only used to build the filename.
PRESSURE_VARS = ['u_component_of_wind', 'v_component_of_wind', 'temperature',
                 'relative_humidity', 'specific_humidity', 'vertical_velocity', 'geopotential']

# Single-level variables must be requested in two groups. total_precipitation is an ACCUMULATED
# field and the rest are INSTANTaneous; CDS writes each step type to its own netCDF and returns a
# zip when both are asked for at once, whatever download_format says. Asking separately keeps every
# download a plain .nc. (This is also why the first download Prof. Singh supplied was named
# "...stepType-instant.nc" and contained no rainfall.)
SINGLE_GROUPS = [
    (['total_precipitation'], 'tp'),
    (['mean_sea_level_pressure', '10m_u_component_of_wind', '10m_v_component_of_wind',
      '2m_temperature', 'sea_surface_temperature'], 'sfc'),
]

# Single-level data is fetched hourly: total_precipitation is an hourly accumulation, and having
# it hourly means exact 3-hourly totals can be built by summing three values. Pressure-level data is
# fetched 3-hourly, which matches the existing Kyarr WRF data and lets all seven variables fit in a
# single request (4,480 fields, accepted; the hourly equivalent is 13,440 and is rejected).
HOURS = [f'{h:02d}:00' for h in range(24)]
HOURS_3 = [f'{h:02d}:00' for h in range(0, 24, 3)]


def months_in(start, end):
    """Split an inclusive date range into (year, month, [days]) pieces."""
    a = dt.date.fromisoformat(start); b = dt.date.fromisoformat(end)
    out, cur = [], a
    while cur <= b:
        y, m = cur.year, cur.month
        days = []
        while cur <= b and (cur.year, cur.month) == (y, m):
            days.append(f'{cur.day:02d}'); cur += dt.timedelta(days=1)
        out.append((y, m, days))
    return out


def requests_for(storm):
    """Yield (dataset, request, storm, filename, n_fields)."""
    start, end = STORMS[storm]
    for y, m, days in months_in(start, end):
        base = dict(product_type=['reanalysis'], year=[str(y)], month=[f'{m:02d}'],
                    day=days, time=HOURS, area=AREA, data_format='netcdf',
                    download_format='unarchived')
        n_times = len(days) * len(HOURS)
        for group, tag in SINGLE_GROUPS:
            yield ('reanalysis-era5-single-levels', dict(base, variable=group), storm,
                   f'era5_single_{storm}_{y}{m:02d}_{tag}.nc', len(group) * n_times)
        per_day = len(PRESSURE_VARS) * len(LEVELS) * len(HOURS_3)
        chunk = max(1, MAX_FIELDS // per_day)          # days that fit in one request
        for i in range(0, len(days), chunk):
            part = days[i:i + chunk]
            tag = '' if len(part) == len(days) else f'_d{part[0]}-{part[-1]}'
            yield ('reanalysis-era5-pressure-levels',
                   dict(base, variable=PRESSURE_VARS, pressure_level=LEVELS,
                        time=HOURS_3, day=part), storm,
                   f'era5_pressure_{storm}_{y}{m:02d}{tag}.nc', per_day * len(part))


def unzip_in_place(path):
    """CDS returns a zip when a request spans more than one step type. Replace it with the single
    netCDF inside, so callers always get a .nc at the path they asked for."""
    import zipfile
    if not zipfile.is_zipfile(path):
        return
    with zipfile.ZipFile(path) as z:
        members = [n for n in z.namelist() if n.endswith('.nc')]
        if len(members) != 1:
            print(f'    NOTE {os.path.basename(path)} is a zip holding {len(members)} netCDFs: '
                  f'{members}; left as a zip, split it by hand')
            return
        data = z.read(members[0])
    with open(path, 'wb') as f:
        f.write(data)


def path_for(storm, fname):
    return os.path.join(OUT, storm, fname)


def have(storm, fname):
    p = path_for(storm, fname)
    return os.path.exists(p) and os.path.getsize(p) > 0


def load_state():
    try:
        with open(STATE, encoding='utf-8') as f: return json.load(f)
    except Exception:
        return {}


def save_state(s):
    os.makedirs(OUT, exist_ok=True)
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(s, f, indent=1)
    os.replace(tmp, STATE)


def is_offline(exc):
    """True when an exception means "could not reach CDS", not "CDS said no".

    This distinction decides whether a queued request id is kept or thrown away, so it is worth
    being strict about: a request that has already waited hours in the queue must survive a dropped
    connection, and only an explicit 404 from CDS proves the job is really gone.
    """
    resp = getattr(exc, 'response', None)
    code = getattr(resp, 'status_code', None)
    if code is not None:
        return code in (408, 429, 500, 502, 503, 504)      # server-side/transient HTTP
    text = f'{type(exc).__name__} {exc}'.lower()
    needles = ('connection', 'timeout', 'timed out', 'unreachable', 'temporary failure',
               'name resolution', 'getaddrinfo', 'dns', 'network is', 'ssl', 'reset by peer',
               'max retries', 'remote end closed', 'broken pipe')
    return any(n in text for n in needles)


def is_gone(exc):
    """True only when CDS explicitly reports the job as not found."""
    code = getattr(getattr(exc, 'response', None), 'status_code', None)
    if code == 404:
        return True
    text = f'{exc}'.lower()
    return '404' in text or 'not found' in text


def stamp():
    return dt.datetime.now().strftime('%H:%M:%S')


def main(argv):
    dry = '--dry-run' in argv
    status_only = '--status' in argv
    names = [a for a in argv[1:] if not a.startswith('-')]
    todo = names or list(STORMS)
    unknown = [n for n in todo if n not in STORMS]
    if unknown:
        sys.exit(f'unknown storm(s) {unknown}; choose from {list(STORMS)}')

    items = [r for s in todo for r in requests_for(s)]
    for _, _, storm, _, _ in items:
        os.makedirs(os.path.join(OUT, storm), exist_ok=True)

    if dry:
        for _, _, _, fname, fields in items:
            print(f'  {"have  " if have(_, fname) else "queue "} {fname}  ({fields:,} fields)')
        print(f'\n{len(items)} request(s); dry run only - nothing downloaded')
        return

    import cdsapi
    rc = os.path.join(os.path.expanduser('~'), '.cdsapirc')
    if not os.path.exists(rc):
        sys.exit(f'No CDS credentials at {rc}. See the instructions at the top of this file.')
    # cdsapi defaults to retry_max=500, sleep_max=120 - up to 16.7 hours of blocking retries
    # inside a single call. That swallows an outage whole: the loop below cannot keep queued job
    # ids alive or log anything while cdsapi is busy sleeping. Fail fast instead and let this
    # script's own handling (is_offline / is_gone) decide what to do.
    client = cdsapi.Client(quiet=True, retry_max=3, sleep_max=20)
    jobs = load_state()

    pending = [it for it in items if not have(it[2], it[3])]
    print(f'{len(items)} request(s) total, {len(items)-len(pending)} already downloaded, '
          f'{len(pending)} to go. One request per dataset at a time, as ECMWF requires.')

    if status_only:
        for _, _, storm, fname, _ in items:
            state = 'downloaded' if have(storm, fname) else ('queued' if fname in jobs else 'pending')
            print(f'  {state:<11} {fname}')
        return

    failed = []
    while pending:
        # top up the queue
        for it in pending:
            dataset, req, storm, fname, fields = it
            if fname in jobs:
                continue
            active_here = sum(1 for x in pending if x[0] == dataset and x[3] in jobs)
            if active_here >= MAX_PER_DATASET:
                continue
            try:
                job = client.client.submit(dataset, req)
                jobs[fname] = job.request_id
                save_state(jobs)
                print(f'[{stamp()}] submitted  {fname}  ({fields:,} fields)')
            except Exception as e:
                msg = str(e).strip().splitlines()[-1]
                if is_offline(e):
                    print(f'[{stamp()}] offline - will submit {fname} when the connection returns')
                else:
                    print(f'[{stamp()}] SUBMIT FAILED {fname}: {msg}')
                    failed.append(fname); pending.remove(it)
                break

        # collect anything that has finished
        progressed = False
        for it in list(pending):
            dataset, req, storm, fname, fields = it
            rid = jobs.get(fname)
            if not rid:
                continue
            try:
                remote = client.client.get_remote(rid)
                st = remote.status
            except Exception as e:
                if is_gone(e):
                    print(f'[{stamp()}] job for {fname} no longer exists at CDS; will resubmit')
                    jobs.pop(fname, None); save_state(jobs)
                elif is_offline(e):
                    # Keep the request id. It is still queued at CDS and will still be there when
                    # the connection returns; resubmitting would send it to the back of the queue.
                    print(f'[{stamp()}] offline - keeping {fname} queued ({type(e).__name__})')
                else:
                    print(f'[{stamp()}] status check failed for {fname}: {str(e)[:70]}; '
                          f'keeping the job and retrying')
                continue
            if st == 'successful':
                target = path_for(storm, fname)
                try:
                    remote.download(target)
                except Exception as e:
                    # The result stays on the CDS server for days, so a failed transfer is only a
                    # delay. Leave the id in place and try again on the next pass.
                    print(f'[{stamp()}] download of {fname} interrupted ({type(e).__name__}); '
                          f'will retry - the result is still held at CDS')
                    if os.path.exists(target) and os.path.getsize(target) == 0:
                        os.remove(target)
                    continue
                unzip_in_place(target)
                size = os.path.getsize(target) / 1e6
                print(f'[{stamp()}] DOWNLOADED {fname}  ({size:.0f} MB)')
                jobs.pop(fname, None); save_state(jobs)
                pending.remove(it); progressed = True
            elif st == 'failed':
                print(f'[{stamp()}] JOB FAILED {fname}; will retry on next run')
                jobs.pop(fname, None); save_state(jobs)
                failed.append(fname); pending.remove(it); progressed = True

        if pending and not progressed:
            queued = sum(1 for x in pending if x[3] in jobs)
            print(f'[{stamp()}] waiting - {queued} queued at CDS, '
                  f'{len(pending)-queued} not yet submitted, {len(pending)} left in total')
            time.sleep(POLL)

    print(f'\nall done. {len(failed)} failed' if failed else '\nall done.')
    if failed:
        print('  ' + ', '.join(failed))
        print('Re-run the script to retry them.')


if __name__ == '__main__':
    main(sys.argv)
