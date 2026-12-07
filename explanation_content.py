"""Content of the explanation document: one entry per element of the manuscript.

Written for a reader with no background in the project: jargon is defined where it first matters,
and the primer below explains the whole study before the entry-by-entry part begins.

Each entry carries the tag that appears as a blue marker in Kyarr_paper_linked.docx.
Edit this file, then run `python build_explanations.py` to regenerate the Word document.
"""

# ---------------------------------------------------------------------------- primer
# (heading, [paragraph, ...]) - rendered before the index.
PRIMER = [
 ('The problem in one page', [
  'A tropical cyclone is a large rotating storm that forms over warm ocean water. The damage it does '
  'comes from wind, from storm surge, and from rain. This study is about the rain: specifically, '
  'about predicting how much rain will fall, and where, over the next few hours.',

  'Forecasters predict rain in two very different ways. The first is a physics simulation: a '
  'computer model divides the atmosphere into a three-dimensional grid of boxes and steps forward in '
  'time, solving the equations of fluid motion and thermodynamics in every box. The model used here '
  'is WRF, the Weather Research and Forecasting model, which is one of the standard research models '
  'worldwide. The second way is extrapolation: take the rain you can currently observe and push it '
  'forward along its recent motion. That sounds crude, but over the next hour or two it is very hard '
  'to beat, because the atmosphere simply has not had time to change much.',

  'Over land, the second approach normally uses weather radar, and in the last ten years deep '
  'learning has made it work remarkably well: a neural network is shown thousands of hours of radar '
  'images and learns how rain patterns evolve. That is the body of work this paper positions itself '
  'against, and it is also why this paper could not simply reuse it. **The Arabian Sea has almost no '
  'radar coverage.** There is no stream of radar images to learn from or to extrapolate. Whatever '
  'skill is available has to come from the physics simulation and from satellites.',

  'So the question becomes: the WRF simulation produces a rainfall forecast, and we know it is '
  'imperfect. Can a neural network be trained to correct it - to take WRF\'s rainfall and nudge it '
  'towards what actually happened? That is called post-processing, and it is an established idea. '
  'This paper tests how well it works for one intense cyclone, and, more importantly, tests whether '
  'the improvement is real or an artefact of how forecasts are scored.',
 ]),

 ('The vocabulary', [
  '**WRF** - the Weather Research and Forecasting model, the physics simulation that produces the '
  'rainfall forecast being corrected. Developed by NCAR in the United States and used worldwide.',

  '**CNTL and DA** - the two WRF runs compared throughout. CNTL ("control") is the simulation run in '
  'the ordinary way. DA is the same simulation with one change: before it starts, its description of '
  'the current atmosphere is improved using real observations. Everything after the starting moment '
  'is identical physics, so every later difference between the two traces back to that better start.',

  '**Data assimilation** - the technique that produces the DA run. A weather model needs to know the '
  'state of the atmosphere right now before it can predict tomorrow, and that state is never known '
  'exactly. Assimilation blends a first-guess state with real observations - weather balloons, '
  'ships, buoys, satellite measurements - weighting each by how reliable it is, to produce a better '
  'starting point. "3DVAR" is the particular mathematical method used here.',

  '**IMERG** - a NASA satellite rainfall product. It combines measurements from a fleet of satellites '
  'into a global rain map every half hour. Over an ocean with no radar and no rain gauges it is '
  'essentially the only observation available, so in this paper IMERG plays the role of truth. It is '
  'not perfect truth - it misses short bursts of very intense rain - and the paper says so.',

  '**Post-processing** - correcting a model forecast after the model has run, using statistics rather '
  'than more physics. If a model is known to always forecast too much rain, the simplest '
  'post-processing is to multiply its output by a number less than one. A neural network is a much '
  'more flexible version of the same idea.',

  '**Neural network, transformer, U-Net** - a neural network is a function with millions of adjustable '
  'numbers, tuned by showing it examples until its output matches the answer. A transformer is a '
  'particular design that is good at relating things across a sequence - here, across the last four '
  'moments in time. A U-Net is a different, older design used here as a fair comparison, so that any '
  'advantage can be attributed to the transformer rather than to neural networks in general.',

  '**Lead time** - how far ahead the forecast reaches. A 3-hour lead means predicting the rain three '
  'hours from now. Short leads are easier.',

  '**Persistence** - the simplest possible forecast: assume the next three hours look like the last '
  'three. "Advected persistence" is slightly cleverer: it also slides the rain pattern along the '
  'direction it has been moving. Any useful method must beat these, otherwise it is adding nothing.',

  '**RMSE** - root-mean-square error. Take the difference between forecast and observed rainfall at '
  'every point on the grid, square it, average, take the square root. One number; lower is better. '
  'It is the most common forecast score and, as this paper shows, it can be badly misleading.',

  '**FSS** - Fractions Skill Score. Instead of comparing point against point, it compares the '
  '*fraction* of a neighbourhood that is raining in the forecast with the fraction in the '
  'observations. By widening the neighbourhood you find the spatial scale at which the forecast '
  'becomes trustworthy, which is far more useful than a single error number.',

  '**Frequency bias** - of all the places the forecast says it will rain, compared with all the places '
  'it actually rained, what is the ratio? A value of 1 is correct. Above 1 means the forecast rains '
  'over too large an area; below 1 means too small. It is the score that catches a forecast that '
  'smears rain over everything.',

  '**Held-out window, cross-validation, bootstrap** - three ways of being honest. The held-out window '
  'is a stretch of time the model never saw during training, kept aside to test on. Cross-validation '
  'repeats that test several times at different points in the record, so a result cannot depend on '
  'one lucky choice. A bootstrap estimates how uncertain a number is by recomputing it thousands of '
  'times on resampled data; if the resulting range of plausible values includes zero, the apparent '
  'improvement could easily be chance.',
 ]),

 ('What was actually done', [
  '**1. The simulations.** Professor Singh ran WRF twice over Cyclone Kyarr, which crossed the Arabian '
  'Sea between 24 and 31 October 2019: once normally (CNTL) and once with data assimilation (DA). '
  'Both produce a rainfall field every three hours over a grid covering the sea.',

  '**2. The observations.** The corresponding NASA IMERG satellite rainfall was collected and added up '
  'to the same three-hour windows and the same grid, so forecast and observation could be compared '
  'cell by cell for the same stretch of time.',

  '**3. The network.** A transformer was trained to look at four consecutive moments of the simulated '
  'atmosphere - winds, temperature, humidity, and the rainfall so far - and predict the rain in the '
  'next window.',

  '**4. Two separate experiments.** Experiment A trains the network to predict *WRF\'s own* future '
  'rainfall. That sounds circular, but it answers a precise question: can the network learn anything '
  'at all from the simulated atmosphere? Experiment B trains it to predict the *observed* IMERG '
  'rainfall, which is the real task.',

  '**5. The honest part.** Every result is compared against baselines that cost nothing: persistence, '
  'a forecast of no rain at all, and WRF simply blurred and rescaled. Every number carries an '
  'uncertainty range. Every decision about model design was made on cross-validation folds, never on '
  'the held-out test data, and the paper states exactly how many times the held-out data were looked '
  'at.',
 ]),

 ('What was found, and why the awkward result is the point', [
  'The headline number looks excellent: against the satellite observations, the network roughly '
  'halves the error of the raw WRF forecast. A paper could stop there. This one does not, because '
  'of a single awkward check.',

  '**A forecast of no rain anywhere scores better than the raw WRF simulation.** An empty map, with '
  'zero skill and zero information, beats a full physics simulation on RMSE. That is not a sign that '
  'WRF is useless; it is a sign that RMSE is the wrong judge. When a model puts a realistic storm '
  '300 km away from where it really was, it gets punished twice - once for the rain it missed, and '
  'once for the rain it invented somewhere else. An empty map is punished only once.',

  'It follows that *anything* which weakens or smears the forecast will improve RMSE without '
  'improving the forecast. So the paper adds the baseline that really matters: take WRF\'s rainfall, '
  'blur it, rescale it, and nothing else. No learning at all. Against that baseline, the network\'s '
  'error advantage largely disappears - it wins in only one of eight comparisons.',

  'What survives is narrower and genuinely useful. The network is measurably better at the *shape* '
  'of the rain: it keeps a compact, intense storm core instead of a smear, and it gets the size of '
  'the raining area right. Using the FSS measure, forecasts built on the DA run become trustworthy '
  'at a scale of about 50 km, against about 150 km for raw or blurred WRF.',

  'And the largest finding is not about the network at all. The dominant error is **where the storm '
  'is**. Data assimilation cuts the track error by 42 per cent and the displacement of the rainfall '
  'by 65 per cent. No amount of post-processing can move a storm that was simulated in the wrong '
  'place - the network never sees the real storm position, so it cannot know it is wrong. Improving '
  'the starting conditions of the simulation helps far more than correcting its output afterwards.',
 ]),

 ('The storm and the study, in dates and numbers', [
  '**23 October 2019** - the satellite rainfall record used here begins, one day before the '
  'simulations, so that the first forecast window already has observed rain behind it.',

  '**24 October 2019, 0000 UTC** - both WRF simulations start. Three hours later, at 0300 UTC, the '
  'India Meteorological Department classifies the system as a depression. On this first day the '
  'control run\'s storm centre is only about 51 km from the observed position.',

  '**27 October 2019, 0000 UTC** - Kyarr reaches super cyclonic storm intensity: winds of about 130 '
  'knots, roughly 240 km/h, and a central pressure of 922 hPa. It holds that intensity for 51 hours. '
  'Only one other storm in the Arabian Sea has reached this category since 1965.',

  '**28 October 2019, 0000 UTC** - the held-out test period begins. Everything from here to the end '
  'is data the network never saw during training: 24 consecutive three-hour windows. Figure 6 shows '
  'the first of them, 0000 to 0300 UTC.',

  '**30 October 2019** - a second cyclone, Maha, develops over the same sea. By the seventh day of '
  'the simulation the control run\'s track error has grown to about 263 km.',

  '**30-31 October 2019, 2100 to 0000 UTC** - the final held-out window, shown in Figure 7, where the '
  'control storm has drifted onto the western edge of the model domain and Maha appears in the '
  'corner.',

  '**31 October 2019, 0000 UTC** - the simulations end. Total span: 168 hours, output every 3 hours, '
  'giving 57 snapshots, 56 rainfall windows and 52 usable training examples (each example needs four '
  'consecutive snapshots of input plus one to predict).',

  'The grid covers 58.1 to 73.8 degrees East and 12.0 to 22.0 degrees North - about 1700 km by 1100 '
  'km of the Arabian Sea - as 68 by 102 points roughly 16.5 km apart, on ten pressure levels from '
  '1000 hPa near the sea surface up to 100 hPa in the stratosphere. The transformer has 156,806 '
  'adjustable parameters and the U-Net it is compared against has 217,458.',
 ]),

 ('Abbreviations used in the paper', [
  '**ARW** - Advanced Research WRF, the research version of the WRF model.',
  '**ATMS, AMSU-A, MHS** - three satellite instruments that measure microwave radiation from the '
  'atmosphere, from which temperature and humidity profiles are derived. Their data feed the DA run.',
  '**CC** - correlation coefficient, a measure of pattern agreement from -1 to +1.',
  '**CNTL** - the control simulation, run without data assimilation.',
  '**CSI** - critical success index, a categorical score combining hits, misses and false alarms.',
  '**CV** - cross-validation, repeating a test at several points in the record.',
  '**DA** - data assimilation, or the simulation that uses it.',
  '**FB** - frequency bias, the ratio of forecast rain area to observed rain area; 1 is correct.',
  '**FNL** - the "final" global atmospheric analysis issued by NCEP, used to start the simulations '
  'and to supply conditions at the edges of the model domain.',
  '**FSS** - Fractions Skill Score, which compares rain fractions over a neighbourhood rather than '
  'point by point.',
  '**GPM** - Global Precipitation Measurement, the NASA satellite mission behind IMERG.',
  '**hPa** - hectopascal, the unit of air pressure. Sea level is about 1013 hPa; Kyarr\'s centre '
  'reached 922 hPa. Also used as a vertical coordinate: "850 hPa" means the height where pressure '
  'is 850 hPa, roughly 1.5 km up.',
  '**IBTrACS** - International Best Track Archive for Climate Stewardship, the standard record of '
  'where cyclones actually were.',
  '**IMD** - India Meteorological Department, the national forecasting agency, which issued the '
  'official report on Kyarr.',
  '**IMERG** - Integrated Multi-satellitE Retrievals for GPM, the NASA satellite rainfall product '
  'used as the observational truth in this study.',
  '**kt** - knots, nautical miles per hour. 130 kt is about 240 km/h.',
  '**MAE** - mean absolute error, the average size of the errors without squaring them.',
  '**NCAR** - National Center for Atmospheric Research (United States), which develops WRF.',
  '**NCEP** - National Centers for Environmental Prediction (United States), which produces the FNL '
  'analyses and the observation archives used by the assimilation.',
  '**NWP** - numerical weather prediction, that is, physics-based weather simulation.',
  '**POD** - probability of detection, the fraction of observed rain events the forecast caught.',
  '**RMSE** - root-mean-square error, the standard error score, in millimetres per three hours here.',
  '**SR** - success ratio, the fraction of forecast rain events that were real.',
  '**TC** - tropical cyclone.',
  '**UTC** - Coordinated Universal Time, the reference time used in meteorology. Indian Standard '
  'Time is 5 hours 30 minutes ahead, so 0000 UTC is 0530 IST.',
  '**WRF** - Weather Research and Forecasting model, the physics simulation whose rainfall forecast '
  'is being corrected.',
  '**3DVAR** - three-dimensional variational assimilation, the method used to blend observations '
  'into the model\'s starting conditions.',
 ]),

 ('How to read the entries', [
  'The rest of this document has one entry per marker in the paper, in the order they appear. Each '
  'entry has up to five parts: **In plain words**, what the element is actually saying; **Why it is '
  'in the paper**, the job it does in the argument; **Terms used here**, any jargon defined; **Where '
  'it comes from**, the source of the numbers or claims; and **Likely question**, the objection a '
  'reviewer or examiner would raise, with the answer.',
 ]),
]

# ---------------------------------------------------------------------------- entries
# kind: Front | Section | Paragraph | Equation | Table | Figure | Back
B = []
def add(tag, kind, where, title, says, why, source='', ask='', terms=''):
    B.append(dict(tag=tag, kind=kind, where=where, title=title, says=says, why=why,
                  source=source, ask=ask, terms=terms))

# ---------------------------------------------------------------- front matter
add('E01', 'Front', 'Title', 'The title',
    'The title states what the study concluded rather than what it did. "What learned post-processing '
    'can and cannot correct" is the finding: a neural network can fix some kinds of error in a '
    'rainfall forecast and is powerless against others. The three ingredients then follow - deep '
    'learning (the network), data assimilation (improving the simulation\'s starting conditions) and '
    'satellite verification (checking the answer against observations) - and finally the storm and '
    'the year, so the reader knows exactly which case is being studied.',
    'Most titles in this field promise a capability: "a deep learning approach for cyclone rainfall '
    'prediction". A title like that would be a promise this study cannot keep, because it rests on a '
    'single storm. Naming the limitation in the title is what makes everything after it credible. It '
    'also sets the reader\'s expectation correctly, so the negative result in Section 3.4 arrives as '
    'the point of the paper rather than as a disappointment.',
    ask='"Is it too long?" It is 24 words, which is normal for Theoretical and Applied Climatology. '
        'If an editor objects, everything before the colon can stand alone as the title and the rest '
        'becomes the subtitle.')

add('E02', 'Front', 'Authors and affiliations', 'Authors, affiliations and the corresponding author',
    'Three authors with two affiliations. Nirmit Pujara and Nishant Kumar are at SCORE, the School of '
    'Computer Science Engineering and Information Systems. Professor Kuvar Satya Singh is at CDMM, '
    'the Centre for Disaster Mitigation and Management. The asterisk marks him as the corresponding '
    'author, and his VIT email is given below.',
    'The corresponding author is the single person a journal deals with: they submit the manuscript, '
    'receive the reviewers\' comments, answer them, approve the proofs, and remain the contact point '
    'for anyone with questions after publication. That responsibility normally sits with the senior '
    'author supervising the work. The two affiliations also tell a reviewer something useful - this '
    'is a collaboration between a computing school and a disaster-management centre, which explains '
    'why the paper combines machine learning with cyclone meteorology.',
    source='The affiliation wording and the 632014 pin code follow the format in Ashok and Singh '
           '(2025), the supervisor\'s own published paper on this storm.')

add('E03', 'Front', 'Abstract', 'The abstract',
    'A single paragraph that compresses the whole paper. It moves through five stages: why the '
    'Arabian Sea is a hard place to forecast rain (no radar, so skill must come from simulation and '
    'satellite); what was done (a transformer applied to two WRF runs, checked against IMERG); the '
    'result of the controlled experiment (skill over persistence grows with lead time); the result of '
    'the real test (the network does not reliably beat simply smoothing and rescaling WRF, winning '
    'only one of eight comparisons, but does improve heavy-rain structure and rain-area bias); and '
    'the overarching finding (the dominant error is storm position, which assimilation fixes far '
    'better than post-processing can).',
    'For most readers the abstract is the entire paper - it is what appears in search results and '
    'what a busy reviewer reads first. Its structure here is deliberate: the unflattering result and '
    'the genuine gain both appear, in that order, with no softening. If a reviewer discovered the '
    'zero-forecast finding in Section 3 after reading an abstract that had concealed it, they would '
    'reasonably distrust every other claim in the paper. Disclosing it up front costs nothing and '
    'buys credibility for everything else.',
    source='Every number quoted here reappears in Section 3 with its uncertainty range and the '
           'context needed to interpret it.',
    ask='"Why lead with what sounds like a failure?" Because it is not a failure, it is the '
        'contribution. The finding that error-based scores reward smoothing rather than skill is '
        'useful to everyone working on cyclone rainfall, and it generalises well beyond this storm.')

add('E04', 'Front', 'Keywords', 'Keywords',
    'Six terms separated by full stops, which is the Springer house style: tropical cyclone rainfall, '
    'Arabian Sea, deep learning, forecast post-processing, data assimilation, spatial verification.',
    'Keywords determine who finds the paper. The two doing the most work here are "forecast '
    'post-processing" and "spatial verification", because they place the study in the weather '
    'verification literature rather than among general machine-learning papers. That is the audience '
    'most likely to find the result useful, and the one best equipped to judge it.',
    terms='**Spatial verification** is the branch of forecast evaluation concerned with comparing '
          'forecast and observed patterns rather than individual grid points - exactly the problem '
          'this paper runs into.')

# ---------------------------------------------------------------- introduction
add('E05', 'Section', 'Section 1', 'Section 1 - Introduction, as a whole',
    'Six paragraphs that narrow from a general problem to this specific study. In order: tropical '
    'cyclone rain matters and is getting worse; the obvious modern solution (radar-based deep '
    'learning) cannot be used here; two other routes exist (post-processing and data assimilation); '
    'there is a trap in how rainfall forecasts are scored; here are the three questions this paper '
    'asks; and here is how the paper is laid out.',
    'An introduction has one job: to make the research question feel inevitable rather than arbitrary. '
    'Each paragraph closes off one possibility until only this study\'s approach remains. By the end '
    'a reader should feel that anyone facing this problem would have done roughly this.')

add('E06', 'Paragraph', 'Section 1, paragraph 1', 'Why this storm and this ocean matter',
    'Tropical cyclones are among the most destructive natural hazards, and rain is one of the worst '
    'of their effects. The Arabian Sea has seen a clear increase in the number of extremely severe '
    'cyclonic storms in recent decades, and high-resolution climate experiments suggest a warming '
    'world will make the rain from such storms heavier still. Kyarr itself reached a peak intensity '
    'of 130 knots - about 240 km/h - with a central pressure of 922 hPa, and was only the second '
    'storm ever recorded in this basin to reach "super cyclonic storm" status since 1965.',
    'This paragraph does two things at once. It establishes that the case was chosen because it '
    'matters, not because the data happened to be available, and it converts a single historical '
    'storm into an example of a growing problem - which is what makes the study worth reading for '
    'someone who does not care about October 2019 specifically.',
    terms='**Central pressure** is the air pressure at the storm\'s centre; lower means a more '
          'intense storm. Ordinary sea-level pressure is about 1013 hPa, so 922 hPa is extreme. '
          '**Super cyclonic storm** is the India Meteorological Department\'s highest category.',
    source='Intensity, pressure and the "second since 1965" statement come from the India '
           'Meteorological Department\'s official report on Kyarr. The increasing-frequency trend is '
           'from Murakami et al. (2017) and Deshpande et al. (2021); the future-rainfall projection '
           'is from Pathaikara et al. (2026).')

add('E07', 'Paragraph', 'Section 1, paragraph 2', 'Why the obvious modern method cannot be used here',
    'Deep learning has genuinely transformed short-range rain forecasting over the last decade, '
    'through a sequence of increasingly capable designs - convolutional recurrent networks, then '
    'generative models, then space-time transformers. The paragraph then delivers the catch: every '
    'one of those systems learns by extrapolating observed radar reflectivity, and the Arabian Sea '
    'has essentially no offshore radar. Without radar there is nothing for those methods to '
    'extrapolate, so skill must come from numerical weather prediction and satellite retrievals '
    'instead.',
    'This is the paragraph that justifies the entire study. The first question any reviewer or '
    'examiner will ask is "why not just use an existing nowcasting model?" - and the answer is that '
    'the input those models require does not exist over this ocean. Stating it early, with citations '
    'to the actual state of the art, prevents the question from being asked later as a criticism.',
    terms='**Radar reflectivity** is what a weather radar measures: how strongly raindrops bounce the '
          'radar beam back, which indicates rainfall intensity. It needs a ground station within '
          'a few hundred kilometres, so coverage over open ocean is almost nonexistent. '
          '**Nowcasting** means forecasting over the next few hours, as opposed to days.',
    source='Shi et al. (2015) for convolutional recurrent networks, Ravuri et al. (2021) for the '
           'generative approach, Gao et al. (2022) for space-time transformers.')

add('E08', 'Paragraph', 'Section 1, paragraph 3', 'The two routes that remain open',
    'Having ruled out radar extrapolation, the paragraph introduces the two alternatives this paper '
    'compares. The first is statistical post-processing: let the physics model run, then correct its '
    'output using statistics, an approach with a long track record and one where neural networks have '
    'recently become competitive - including for gridded rainfall over India. The second is data '
    'assimilation: rather than correcting the output, improve the input, by using real observations '
    'to give the model a better description of the atmosphere at the moment it starts. Assimilation '
    'is known to reduce cyclone track errors over the north Indian Ocean, including for Kyarr itself.',
    'The paper\'s third research question is a direct comparison between these two routes, so both '
    'must be introduced as established, respectable options before they are weighed against each '
    'other. The citation of Ashok and Singh (2025) at the end of the paragraph also quietly does '
    'something important: it places the WRF simulations used in this study in their published '
    'context, since that is the paper describing them.',
    terms='**Statistical post-processing** means correcting a forecast afterwards using patterns in '
          'past errors, without changing the physics. **Data assimilation** means improving the '
          'starting conditions before the simulation runs.',
    source='Vannitsem et al. (2021) is the standard review of post-processing; Rasp and Lerch (2018), '
           'Gronquist et al. (2021) and Schultz et al. (2021) cover neural-network post-processors; '
           'Mishra Sharma and Mitra (2024) is the Indian precipitation example; Makar et al. (2025) '
           'and Ashok and Singh (2025) cover assimilation for this region.')

add('E09', 'Paragraph', 'Section 1, paragraph 4', 'The scoring trap, stated before it is encountered',
    'A forecast that produces a perfectly realistic storm in slightly the wrong place is punished '
    'twice by any score that compares grid point against grid point: once where rain was observed '
    'and the forecast had none, and again where the forecast put rain and none fell. This "double '
    'penalty" is a known problem and it is why the field developed spatial verification methods - '
    'neighbourhood scores such as FSS, object-based methods that identify and match rain areas, and '
    'decompositions that separate errors of structure, amplitude and location. The paragraph then '
    'draws the consequence that the rest of the paper turns on: a learned post-processor can lower '
    'point-wise error simply by smoothing a displaced forecast, without adding any meteorological '
    'skill whatsoever.',
    'This is the single most important paragraph in the introduction, because it predicts the paper\'s '
    'own main result before any result is shown. It means the zero-rain and blurred-WRF benchmarks '
    'introduced in Section 2.6 arrive as a planned response to a known problem rather than as an '
    'afterthought, and it prepares the reader to interpret the RMSE numbers in Section 3.4 correctly '
    'the first time they see them.',
    terms='**Double penalty** is the standard name for being scored wrong twice over for a single '
          'displacement error.',
    source='Gilleland et al. (2009) and Ebert (2008) review spatial verification; Roberts and Lean '
           '(2008) introduced FSS; Davis et al. (2006) the object-based approach; Wernli et al. '
           '(2008) the structure-amplitude-location decomposition.')

add('E10', 'Paragraph', 'Section 1, paragraph 5', 'The three questions and the four contributions',
    'The study asks three things. First, in a controlled setting where the model\'s own output is '
    'treated as truth, can a network extract useful information from the simulated atmosphere at all, '
    'and does that depend on how far ahead it is forecasting? Second, measured against real satellite '
    'observations, what does a learned correction add beyond simple statistical post-processing of '
    'the same forecast? Third, how does data assimilation change what is left for post-processing to '
    'fix? Four contributions are then claimed: the evaluation protocol, the lead-time result from the '
    'controlled experiment, the benchmarked observational experiment, and three independent '
    'measurements of the benefit of assimilation.',
    'Reviewers look for an explicit statement of what is new, and it is better to state it plainly '
    'than to leave them to infer it. Listing the evaluation protocol first among the contributions is '
    'a deliberate choice: with only 52 training examples from a single storm, the methodology is the '
    'part of this work that other researchers can actually reuse, and it is what separates a '
    'trustworthy small-data study from an overfitted one.',
    ask='"Can a protocol really count as a contribution?" In a small-data setting, yes. The '
        'pre-registered selection rules and the explicit disclosure of how often the test data were '
        'examined are what allow a reader to believe any of the numbers. Many machine-learning papers '
        'on small geoscience datasets do not do this, which is why their results often fail to '
        'replicate.')

add('E11', 'Paragraph', 'Section 1, paragraph 6', 'The road map',
    'Three sentences saying what each remaining section contains.',
    'A convention in this journal family, and present in the supervisor\'s own manuscripts. It costs '
    'three lines and lets a reviewer jump directly to whichever section they want to scrutinise.')

# ---------------------------------------------------------------- methodology
add('E12', 'Section', 'Section 2', 'Section 2 - Methodology, as a whole',
    'Seven subsections covering, in order: the storm itself, the simulations, the observational data, '
    'the neural network, the experimental design and how leakage was prevented, the benchmarks '
    'everything is compared against, and the scores used to measure success.',
    'The order follows the flow of data: what happened in reality, what was simulated, what was '
    'observed, what was learned from it, how the learning was tested, and how success was measured. '
    'The section is written to a specific standard - a competent reader with the same data should be '
    'able to reproduce the study from this section alone - which is why it contains details such as '
    'the exact split indices and the checkpoint-selection rule.')

add('E13', 'Paragraph', 'Section 2.1', 'What Kyarr actually did',
    'A compact life history. Kyarr formed from a low-pressure area over the southeast Arabian Sea, '
    'became a depression at 0300 UTC on 24 October 2019, and intensified to super cyclonic storm '
    'strength by 0000 UTC on 27 October. It first moved east-northeast, then turned back towards the '
    'west-northwest, held its peak intensity for 51 hours and finally weakened over open water while '
    'drifting west-southwest. It never made landfall. From 30 October a second storm, Maha, was also '
    'present over the same sea.',
    'Two details here are needed later and would be confusing if they appeared for the first time in '
    'the results. The recurving track explains the particular way the simulated storm drifts away '
    'from the observed one in Section 3.1. The presence of Maha explains the second rotating system '
    'that appears in the corner of Figure 7 - without this sentence, a reader would reasonably assume '
    'the model had invented a storm that was not there.',
    terms='**UTC** is Coordinated Universal Time, the standard reference time used in meteorology; '
          'Indian Standard Time is 5 hours 30 minutes ahead. A **depression** is an early, weak stage '
          'of a tropical cyclone. **Landfall** is the moment a storm centre crosses the coast.',
    source='India Meteorological Department (2019), the official post-storm report.')

add('E14', 'Paragraph', 'Section 2.2, paragraph 1', 'How the simulations were configured',
    'The full recipe for the WRF runs. Version 4.0 of the Advanced Research WRF model; two nested '
    'grids, an outer one of 451 x 377 points spaced 15 km apart and an inner moving grid of 221 x 221 '
    'points at 3 km, each with 51 layers stacked vertically through the atmosphere; a specific set of '
    'physics schemes for convection, turbulence, cloud microphysics, radiation and the land surface; '
    'starting conditions taken from a global analysis at 1 degree resolution, with the edges of the '
    'domain updated every six hours; and both runs started at 0000 UTC on 24 October 2019.',
    'A rainfall forecast cannot be judged without knowing the model that produced it. Two WRF '
    'simulations with different physics choices can produce very different rain, so every one of '
    'these settings is part of the result. This level of detail is the norm in modelling papers and '
    'its absence would be the first thing a reviewer flagged.',
    terms='**Nested grids** mean a fine grid sitting inside a coarse one, so detail is concentrated '
          'where it is needed. A **moving nest** follows the storm. **Physics schemes** are the '
          'approximations a model uses for processes too small to simulate directly - how clouds form '
          'droplets, how the sun heats the air, how the sea surface exchanges heat with the '
          'atmosphere. Each named scheme is a published method with its own citation.',
    source='Taken from Ashok and Singh (2025), the supervisor\'s published study of this storm, on his '
           'explicit instruction. Our data files match that paper\'s experiment started at 0000 UTC '
           'on 24 October 2019. Every scheme is cited to its original paper.',
    ask='"Were these simulations run for this study?" They were run by the third author. The research '
        'question in this paper is new; the simulations are the ones described in his earlier work.')

add('E15', 'Paragraph', 'Section 2.2, paragraph 2', 'What the DA run actually assimilates',
    'The DA run improves its starting conditions using 3DVAR - three-dimensional variational '
    'assimilation - and does so only at the initial moment. The method needs to know how much to '
    'trust its first guess relative to the observations, and those statistics were computed for this '
    'region over October and November 2019. The observations folded in are conventional reports '
    '(weather balloons, land weather stations, ships and buoys), surface winds measured by '
    'scatterometer, and radiance measurements from three satellite instruments, corrected for known '
    'systematic errors.',
    'The entire paper compares CNTL against DA, so "DA" has to be defined precisely enough that the '
    'comparison means something. The crucial phrase is "at the initial time": the two runs are '
    'identical in every other respect, so every difference that appears later - in track, in rainfall, '
    'in how well the network can correct them - traces back to that one better starting state. '
    'Without this sentence the comparison would be uninterpretable.',
    terms='**Radiance** is the amount of microwave or infrared energy a satellite detects coming from '
          'the atmosphere; it carries information about temperature and humidity at different '
          'heights. **Scatterometer** winds are measured by bouncing radar off the sea surface and '
          'reading the roughness. **Bias correction** removes an instrument\'s known systematic '
          'offset before its data are used.',
    source='Ashok and Singh (2025), their Sections 2.1 and 2.2 and Tables 2 and 3, which list the '
           'exact observation counts.')

add('E16', 'Paragraph', 'Section 2.2, paragraph 3', 'The data as actually received, and the checks run on it',
    'What arrived for this study was not raw model output but post-processed fields on a regular '
    'latitude-longitude grid of about 16.5 km spacing, covering 58.1 to 73.8 degrees East and 12.0 to '
    '22.0 degrees North, every three hours, on ten pressure levels. The paragraph notes that this '
    'spacing corresponds to the 15 km outer domain rather than the 3 km nest, and that the nest is '
    'too small to cover the region analysed. It then records that the variables were not taken on '
    'trust: the perturbation potential temperature was verified by recomputing it from the '
    'temperature field at every level.',
    'Two separate purposes. The first is to stop a reader assuming the analysis uses '
    'convection-permitting 3 km data, which would imply a level of detail that is not there. The '
    'second is to document that the identification of the variables was established by physics rather '
    'than by trusting a file label - the files carry no model attributes, so each field had to be '
    'checked against what it should be. Stating this is unusual and is precisely the kind of detail '
    'that makes a careful reviewer trust the rest.',
    terms='**Pressure levels** are surfaces of constant air pressure, used as a vertical coordinate '
          'instead of height. **Perturbation potential temperature** is a model variable storing '
          'temperature as a departure from a 300 K reference, which is why it had to be reconstructed '
          'before use.',
    source='Grid spacing and extent were read directly from the data files; the temperature check was '
           'run in code across all levels and times.',
    ask='"How do you know it is the 15 km domain?" The 3 km nest is 221 x 221 points, roughly 660 km '
        'across, while the analysed region is about 1700 km wide - the nest simply cannot cover it. '
        'The paper says the spacing "corresponds to" the outer domain rather than asserting it '
        'outright, because the files contain no attribute naming the domain.')

add('E17', 'Equation', 'Equation (1)', 'Equation (1) - turning a running total into rainfall per window',
    'WRF does not store the rain that fell in each three-hour window. It stores a running total since '
    'the simulation began, which only ever increases. To recover the rain in one window you subtract '
    'consecutive totals. The maximum with zero handles the rare case where that subtraction comes out '
    'slightly negative.',
    'Without this step the network would be trained on a quantity that grows steadily throughout the '
    'run, and most of its apparent skill would come from predicting that upward trend rather than the '
    'weather - a classic way to produce an impressive-looking but meaningless result. The clipping at '
    'zero is a small honesty measure that is worth stating rather than leaving as an undocumented '
    'line of code.',
    ask='"How can a difference of accumulations be negative?" Interpolating the model output onto a '
        'regular grid can introduce very small numerical errors, occasionally making a later total '
        'fractionally smaller than an earlier one. Clipping at zero is the standard treatment.')

add('E18', 'Paragraph', 'Section 2.2, paragraph 4', 'How WRF\'s rain compares with the satellite\'s',
    'Over the whole period WRF produces about 44 per cent more rain than IMERG observed. The '
    'paragraph then dissects that excess rather than just reporting it: the fraction of grid points '
    'that are wet agrees almost exactly between model and observation - 14.05 per cent against 13.66 '
    'per cent - while the single heaviest three-hour accumulation is 221.9 mm in the model against '
    '117.1 mm observed. So the model rains over the right-sized area but far too intensely.',
    'This anticipates and defuses an obvious objection. A reviewer seeing a 44 per cent wet bias '
    'might conclude that the whole study is really about a miscalibrated model, and that any '
    'improvement is just rescaling. Showing that the bias lives in peak intensity and not in rain '
    'area tells the reader precisely what kind of error exists, and explains why the network\'s '
    'calibration step in Equation (5) corrects intensity through a multiplicative gain.',
    source='Computed over all 56 three-hour windows; the values are recorded in the project\'s '
           'analysis_numbers.json alongside the code that produced them.')

add('E19', 'Paragraph', 'Section 2.3', 'The observed rainfall and the observed storm track',
    'Observed rain comes from GPM IMERG V07 Final Run, a NASA product at 0.1 degree resolution '
    'reporting every half hour. 440 of these half-hourly files were used, covering 23 October to 1 '
    'November 2019, with no gaps and no missing values anywhere in the study region. The observed '
    'positions of the storm centre come from IBTrACS, the international archive of best-estimate '
    'cyclone tracks.',
    'IMERG is effectively the only rainfall observation available over this ocean, and the "Final '
    'Run" is the research-grade version produced months later with the best calibration, as opposed '
    'to the quick near-real-time version. Stating the granule count and the absence of gaps matters '
    'more than it might appear: a single missing half-hour would silently make one accumulation too '
    'low, and that error would propagate into every score computed from it.',
    terms='**GPM** is the Global Precipitation Measurement mission, a constellation of satellites. '
          '**IBTrACS** collects the official post-event storm tracks issued by forecast agencies '
          'worldwide; it is the standard reference for where a cyclone actually was.',
    ask='"Is satellite rainfall accurate enough to judge a model against?" It is the standard choice '
        'over data-sparse ocean, and there is no alternative here. It does systematically '
        'under-detect brief, very intense rainfall, which is acknowledged explicitly among the '
        'limitations at the end of Section 3.6 rather than left for a reviewer to point out.')

add('E20', 'Equation', 'Equation (2)', 'Equation (2) - building a three-hour rain total from satellite data',
    'IMERG reports a rate - millimetres per hour - valid over each half-hour period. To convert a '
    'rate into an amount you multiply by the duration, so each half-hourly file contributes its rate '
    'times 0.5 millimetres, and six consecutive files make up one three-hour total matching the WRF '
    'output interval.',
    'This is the step where a mistake would be both invisible and fatal. Using the wrong six files, '
    'or treating a rate as an amount, would misalign forecast and observation and quietly corrupt '
    'every score in the paper. The text states that every window received exactly six files, and that '
    'an explicit timestamp check confirmed the WRF window and the IMERG window with the same index '
    'cover the same three hours of real time.',
    ask='"Which three hours - before or after the timestamp?" The window ENDING at the WRF timestamp. '
        'That matches the convention of Equation (1), where the increment labelled i covers the step '
        'from time i to time i+1.')

add('E21', 'Paragraph', 'Section 2.4, paragraph 1', 'How the network is built',
    'The network sees four consecutive moments in time and predicts the rain in the next one. For '
    'each moment it processes two things separately. A three-dimensional convolution squashes the ten '
    'vertical levels of six atmospheric variables - the two wind components, two temperature '
    'measures, humidity, and a mask marking valid data - down into 24 flat feature maps. A '
    'two-dimensional convolution encodes the rainfall field together with how it changed since the '
    'previous moment, which gives the network a minimal sense of motion. These are combined, shrunk '
    'twice, and then every remaining grid cell is treated as a short sequence of four items and '
    'passed through a transformer that compares them across time. The result is expanded back to full '
    'resolution. The whole thing has 156,806 adjustable parameters.',
    'The design decision worth defending is the last one: attention is applied across time at each '
    'location, not across space. A transformer that compared every location with every other location '
    'would have vastly more parameters, and with 52 training examples it would simply memorise them. '
    'Restricting attention to the time dimension is what makes a transformer usable at this data '
    'size at all.',
    terms='A **convolution** is an operation that slides a small filter across an image to detect '
          'local patterns; it is the standard building block for grid data. **Attention**, the '
          'mechanism inside a transformer, lets the network weigh how much each input moment should '
          'influence the output. **Parameters** are the adjustable numbers tuned during training - '
          'more parameters means more flexibility and more risk of memorising.',
    source='The parameter count is printed by the training code. The structure is drawn in Figure 2.',
    ask='"Why four input times?" At three-hourly spacing, four frames span twelve hours - long enough '
        'to capture how the storm is evolving, short enough that the earliest frame is still part of '
        'the same weather situation.')

add('E22', 'Paragraph', 'Section 2.4, paragraph 2', 'Two output heads, and starting from persistence',
    'The network ends in two separate outputs. One predicts simply whether it will rain above 0.1 mm '
    'at each point. The other predicts the rainfall amount - but not directly. It predicts a '
    '*correction* to be added to the most recent rainfall field it was given.',
    'Both choices address the same awkward property of rain: it is zero at most places most of the '
    'time. If a single output had to produce both the pattern of where it rains and how hard, the '
    'overwhelming number of dry points would drag its predictions towards zero everywhere. Splitting '
    'the two lets each learn its own job. Predicting a correction rather than the field itself means '
    'the network starts from "tomorrow looks like today" - already a decent forecast - and only has '
    'to learn the change, which is a far easier task with 52 examples.',
    terms='This "start from the last observation and learn the change" trick is called a '
          '**persistence anchor** or a residual connection.',
    ask='"Does the anchor flatter the network?" It could, and the paper confronts it directly: a '
        'barely-trained network would collapse back to pure persistence and score deceptively well. '
        'That is exactly why Section 2.4 imposes a minimum of 15 training epochs before a checkpoint '
        'can be selected.')

add('E23', 'Equation', 'Equation (3)', 'Equation (3) - the persistence anchor written down',
    'The predicted rainfall equals the most recent rainfall field plus whatever correction the '
    'network has learned to apply.',
    'It states formally what the previous paragraph described. It also explains why persistence is '
    'used as the benchmark throughout the paper: since the network is literally built as persistence '
    'plus a correction, the fair question is always whether that correction is worth anything.')

add('E24', 'Equation', 'Equation (4)', 'Equation (4) - what the network is trying to minimise',
    'The training objective has two parts added together. The first penalises getting rain-or-no-rain '
    'wrong, using cross-entropy, the standard measure for yes/no predictions. The second penalises '
    'getting the amount wrong, as a squared error - but computed only at points where rain was '
    'actually observed, and on a compressed version of the rainfall where the values have been passed '
    'through a logarithm and divided by a scale factor measured from the training data.',
    'Three deliberate decisions are encoded in this one line. Restricting the amount term to wet '
    'points stops the vast number of dry points from dominating. The logarithm stops a handful of '
    'extreme 200 mm cells from dominating instead - without it the network would spend all its '
    'capacity on the few heaviest cells. And fitting the scale factor on training data only is one of '
    'the leakage controls described in Section 2.5; using the full dataset would leak information '
    'about the test period into training.',
    terms='**Cross-entropy** measures how wrong a probability is: confidently predicting "no rain" '
          'where it rained is penalised heavily. **Squared error** penalises large misses much more '
          'than small ones.',
    ask='"Why not train directly on the score you report?" A squared-error objective is itself part '
        'of the problem this paper identifies in Section 3.6 - it rewards hedging and smoothing. The '
        'paper acknowledges this rather than hiding it, and it is one reason the surviving claims are '
        'made in terms of FSS and frequency bias rather than RMSE.')

add('E25', 'Equation', 'Equation (5)', 'Equation (5) - turning the network output into a forecast',
    'Three steps. The occurrence output is converted to a probability and compared against a '
    'threshold, so points below it are set to no rain. The amount output is converted back from the '
    'compressed logarithmic scale into millimetres. Finally the result is multiplied by a gain. The '
    'threshold is chosen so that the forecast rains over about the right-sized area at the 1 mm '
    'level, and the gain is chosen to do the same jointly at 1, 5 and 10 mm.',
    'A network trained with a squared-error objective systematically hedges: it under-forecasts both '
    'the area and the intensity of rain, because being timid is the safest way to keep squared error '
    'low. Calibration undoes that. The critical point, and the reason this is spelled out, is that '
    'both the threshold and the gain are fitted on validation data only, never on the test period, '
    'and both are refitted separately inside every cross-validation fold.',
    ask='"Is tuning two parameters on validation data not itself a form of fitting?" It is, which is '
        'exactly why they are refitted inside each fold, and why the paper rests its conclusions on '
        'the cross-validation results rather than on the single held-out window.')

add('E26', 'Paragraph', 'Section 2.4, final sentences', 'Training settings and how the final model is chosen',
    'The optimiser is AdamW with a learning rate of 0.0015 and weight decay of 0.0003, decaying along '
    'a cosine schedule over 90 passes through the data. Each training step uses four randomly cropped '
    '48 x 72 patches. Dropout of 0.15 and gradient clipping at 1.0 provide further regularisation. '
    'The version of the network kept at the end is the one that scored best on validation data, with '
    'the restriction that it must be after at least 15 epochs. Reported predictions are averages over '
    'several independently initialised networks.',
    'Random cropping is the main defence against overfitting 52 examples: it multiplies the effective '
    'number of training samples without inventing any data. The 15-epoch floor is explained in the '
    'text rather than left unexplained, because it looks arbitrary otherwise - its purpose is to '
    'prevent the selection process from picking an untrained network that is merely reproducing the '
    'persistence anchor. Averaging over several random initialisations removes the luck of a single '
    'lucky or unlucky starting point.',
    terms='An **epoch** is one complete pass through the training data. **Dropout** randomly switches '
          'off part of the network during training so it cannot rely on any single pathway. '
          '**Gradient clipping** caps how large a single update can be, preventing instability.',
    source='Every setting is listed in Table 9.')

add('E27', 'Paragraph', 'Section 2.5, paragraph 1', 'Why every data split follows the calendar',
    'The 52 training examples overlap each other and are ordered in time, so all splits are '
    'chronological rather than random. The main split trains on examples 0 to 21, uses 22 to 27 for '
    'validation and keeps 28 to 51 completely aside - which corresponds to the 24 three-hour windows '
    'from 0000 UTC on 28 October to 0000 UTC on 31 October, the final three days.',
    'Splitting this data randomly would be catastrophic and the mistake is easy to make. Consecutive '
    'examples share three of their four input frames, so a randomly chosen test example would be '
    'nearly identical to one the network had already trained on, and the reported skill would be '
    'close to meaningless. Splitting by time is the only defensible option, and this sentence exists '
    'to say so explicitly.',
    terms='**Validation data** is used during development to make choices such as when to stop '
          'training. **Held-out** or **test** data is touched only at the very end, to produce the '
          'final reported numbers.')

add('E28', 'Paragraph', 'Section 2.5, paragraph 2', 'The two experiments, and why both are necessary',
    'Experiment A trains the network to predict WRF\'s own future rainfall. Experiment B trains it to '
    'predict the observed IMERG rainfall, which is the task that actually matters. Experiment B also '
    'tries three different sources for the rainfall history fed to the network - the model\'s own '
    'rain, the observed rain, or both - but only the model\'s own rain would be available in a real '
    'forecast, because near-real-time satellite rainfall arrives several hours late. The other two '
    'are therefore upper bounds, not deployable systems. In both experiments, training pools the CNTL '
    'and DA examples from the same time windows.',
    'This separation is the backbone of the paper. A single experiment against observations could not '
    'distinguish between two very different failures: the network cannot learn, or the network learns '
    'fine but the simulation it is correcting is in the wrong place. Experiment A answers the first '
    'question in isolation, by removing model error from the problem entirely. Only then can '
    'Experiment B\'s result be interpreted correctly.',
    terms='An experiment that treats a model\'s own output as truth is called a **perfect-model** or '
          '**identical-twin** experiment. It is a long-established technique for separating '
          'predictability limits from model error.',
    source='The perfect-model reasoning follows Lorenz (1982) and Kalnay (2002).',
    ask='"Why is the best-scoring configuration not the headline?" Because the configuration that '
        'uses observed rainfall history could not be run operationally at a three-hour lead - the '
        'data would not have arrived yet. The paper states this where the configuration is '
        'introduced, so the reader is never misled about what is deployable.')

add('E29', 'Paragraph', 'Section 2.5, paragraph 3', 'Cross-validation, and the checks that are machine-verified',
    'Every decision about the model was made using four rolling-origin cross-validation folds, never '
    'on the held-out window. Each fold uses a four-example validation block immediately before its '
    'test block, with test blocks beginning at examples 22, 30, 37 and 44, so the training set grows '
    'from 18 examples in the first fold to 40 in the last. Every statistic - the normalisation, the '
    'target scale, the occurrence threshold, the gain - is refitted from scratch inside each fold. '
    'Assertions in the code, executed before training starts, confirm that no training or validation '
    'index and no training target falls inside that fold\'s test window.',
    'This is the paragraph that makes the results believable. Growing-window cross-validation is the '
    'correct protocol for data ordered in time, because it mimics the real situation of forecasting '
    'forward from everything known so far. The assertions are mentioned explicitly because a claim of '
    '"no data leakage" is worth very little unless it was actually checked by a machine - it is far '
    'too easy to leak information accidentally through a normalisation statistic.',
    terms='**Rolling-origin** cross-validation repeatedly moves the dividing line forward in time, '
          'training on everything before it and testing on what comes next. **Leakage** is any '
          'situation where information from the test period influences training, which inflates '
          'measured skill.',
    source='Protocol follows Tashman (2000) and Bergmeir and Benitez (2012).')

add('E30', 'Paragraph', 'Section 2.5, paragraph 4', 'An honest count of how often the test data were used',
    'Experiment A\'s held-out window was evaluated four times - a four-member ensemble at 3 hours, a '
    'twelve-member ensemble at 3 hours, the lead-time evaluation at 6 to 12 hours, and some '
    'single-experiment variants scored against IMERG - and none of those evaluations was used to '
    'select a configuration. Experiment B\'s held-out window was evaluated once. The zero-forecast '
    'and blurred-WRF benchmarks were added after Experiment B\'s results had already been seen; their '
    'parameters are fitted on validation data only, and every conclusion drawn from them is re-checked '
    'on all four cross-validation folds.',
    'This is an unusual paragraph to include and it is the most important one in the methodology. '
    'Every time a held-out dataset is examined it loses a little of its independence, because the '
    'researcher\'s later choices are inevitably influenced by what they saw. Most papers never '
    'mention this. Declaring the count - including the genuinely inconvenient admission that two '
    'benchmarks were added after seeing results - is what distinguishes a credible small-data study '
    'from one that has quietly tuned itself on its own test set.',
    ask='"Does adding benchmarks after seeing the results invalidate them?" It would, if the '
        'conclusion rested on the held-out window alone. It does not. Section 3.5 repeats the '
        'blurred-WRF comparison across all four cross-validation folds, and that fold-based result - '
        'which the benchmarks could not have been tuned to - is what the paper actually relies on.')

add('E31', 'Paragraph', 'Section 2.6', 'The five things everything is compared against',
    'Eulerian persistence simply repeats the last rainfall field. Advected persistence estimates how '
    'the rain has been moving and slides the last field along that motion. Raw WRF is the simulation '
    'with no correction at all. A zero forecast predicts no rain anywhere. Blurred WRF takes the '
    'simulated rainfall, smooths it with a Gaussian filter and multiplies it by a gain, with both the '
    'blur width and the gain chosen on validation data. Finally a U-Net with 217,458 parameters is '
    'trained under identical conditions to the transformer.',
    'Each benchmark closes off one specific objection. Persistence: is the network better than doing '
    'nothing at all? Zero: is this score even measuring something meaningful? Blurred WRF: is the '
    'improvement anything more than smoothing and rescaling? U-Net: is the gain due to the '
    'transformer design, or would any neural network do as well? Without the last two the paper would '
    'substantially overclaim, and a reviewer would be right to say so.',
    terms='**Eulerian** means fixed in place; **advected** means carried along with the flow. A '
          '**Gaussian filter** blurs an image by averaging each point with its neighbours.',
    source='The blur width was selected by validation RMSE and came out at 8 grid cells for CNTL and '
           '6 for DA. The U-Net has more parameters than the transformer - 217,458 against 156,806 - '
           'so the comparison is not rigged in the transformer\'s favour.',
    ask='"Why does Experiment B use a different motion estimator?" The method used in Experiment A, '
        'phase correlation, returned zero motion in 23 of the 24 test windows when applied to '
        'satellite rainfall, which would have made advected persistence identical to ordinary '
        'persistence. It was replaced with a direct search over possible shifts. The paper states '
        'this in the text rather than hiding the substitution.')

add('E32', 'Paragraph', 'Section 2.7, opening', 'The two continuous scores',
    'Root-mean-square error and the Pearson correlation coefficient, computed between forecast and '
    'observation across all grid points, with the correlation averaged over the test windows.',
    'These are the two numbers every reader expects to see, so the paper reports them. Much of '
    'Section 3 is then devoted to demonstrating why they are not sufficient on their own when the '
    'storm is in the wrong place.')

add('E33', 'Equation', 'Equation (6)', 'Equation (6) - RMSE written out',
    'Take the difference between forecast and observation at each of the N grid points, square each '
    'difference, average them, and take the square root. Squaring means large errors count '
    'disproportionately; the final square root returns the answer to millimetres.',
    'The paper\'s central argument is about what RMSE does and does not measure, so the reader needs '
    'the exact definition in front of them. In particular, it is the squaring that creates the double '
    'penalty: being 50 mm wrong in two places costs four times as much as being 50 mm wrong in one.')

add('E34', 'Equation', 'Equation (7)', 'Equation (7) - the correlation coefficient',
    'The standard Pearson correlation between the forecast field and the observed field: it measures '
    'whether the two patterns rise and fall together, on a scale from -1 to +1, regardless of their '
    'absolute magnitudes.',
    'Because correlation ignores amplitude entirely, it isolates whether the *pattern* is right. That '
    'is exactly what is needed for the displacement analysis in Section 3.2, where the question is '
    'whether the simulated rain has the right shape in the wrong place - a question RMSE cannot '
    'answer.')

add('E35', 'Paragraph', 'Section 2.7, categorical sentence', 'Scoring rain as a yes-or-no event',
    'Pick a rainfall threshold and classify every grid point four ways: the forecast said rain and it '
    'rained (a hit), it said rain and it did not (a false alarm), it said no rain and it rained (a '
    'miss), or both agreed on no rain. From these counts come the probability of detection, the '
    'success ratio, the critical success index and the frequency bias, all displayed together on a '
    'performance diagram.',
    'Frequency bias is the score that exposes the smoothing problem. A blurred forecast rains lightly '
    'over far too large an area, which produces a frequency bias well above one even while its RMSE '
    'looks respectable. Reporting these alongside RMSE is what allows the paper to show that the '
    'network and the blurred baseline fail in different ways.',
    terms='**Probability of detection** is the fraction of observed rain events the forecast caught. '
          '**Success ratio** is the fraction of forecast rain events that were real. **CSI** combines '
          'both into one number. **Frequency bias** is the ratio of forecast events to observed '
          'events, where 1 is perfect.',
    source='Wilks (2019) for the score definitions, Roebber (2009) for the performance diagram.')

add('E36', 'Equation', 'Equation (8)', 'Equation (8) - the four categorical scores',
    'All four scores written in terms of hits, misses and false alarms.',
    'Grouping them into a single equation makes visible that they are four different views of the '
    'same three counts. That is what makes the performance diagram in Figure 8 readable: because the '
    'four quantities are related, all of them can be shown on one pair of axes.')

add('E37', 'Paragraph', 'Section 2.7, FSS sentence', 'Why a neighbourhood score is needed at all',
    'Instead of asking "did it rain at exactly this point", the Fractions Skill Score asks "what '
    'fraction of the surrounding neighbourhood was raining", and compares that fraction between '
    'forecast and observation. The neighbourhood size can then be varied.',
    'This is the direct answer to the double-penalty problem raised in the introduction. A forecast '
    'that puts the storm 40 km off scores terribly point-by-point but perfectly well once you compare '
    ' 100 km neighbourhoods. By sweeping the neighbourhood size you can answer the genuinely useful '
    'question: at what spatial scale does this forecast become trustworthy?',
    source='Roberts and Lean (2008).')

add('E38', 'Equation', 'Equation (9)', 'Equation (9) - the Fractions Skill Score',
    'One minus the mean squared difference between the forecast and observed neighbourhood fractions, '
    'divided by the sum of their mean squares. The result is 1 for a perfect forecast and 0 when the '
    'forecast and observations have no overlap at that scale.',
    'FSS carries the paper\'s surviving positive claim, so its definition has to be explicit rather '
    'than cited. The threshold for "useful" skill that appears as a grey line in Figure 9 comes from '
    'the same source, and depends on how often it rained in the first place.')

add('E39', 'Paragraph', 'Section 2.7, final paragraph', 'Neighbourhood size, uncertainty, storm tracking and the shift scan',
    'Four methodological details. Unless stated otherwise the FSS neighbourhood is 5 grid cells, '
    'about 83 km. Uncertainty comes from paired bootstrap resampling of the test windows with 2000 '
    'resamples, and a difference is only called significant when its 95 per cent range excludes zero. '
    'The simulated storm centre is found by locating the minimum of smoothed pressure at the 850 hPa '
    'level, starting from the observed position and searching within 250 km of the previous centre, '
    'then compared with the observed track by great-circle distance. Finally, the simulated rainfall '
    'is shifted by every whole-number displacement up to 24 cells in each direction - 2401 '
    'combinations - and the shift that best matches the observations is recorded.',
    'Each detail supports a specific result later. The bootstrap is what converts a difference in '
    'RMSE into a defensible claim rather than an impression. The choice of the 850 hPa level is '
    'explained in the text because at 1000 hPa the storm\'s core lies below the pressure surface and '
    'the tracking would fail. The shift scan is the measurement that turns "the storm is in the wrong '
    'place" into a number in kilometres.',
    terms='A **bootstrap** estimates uncertainty by repeatedly recomputing a statistic on randomly '
          'resampled data. **Paired** means both forecasts are scored on the same resampled windows '
          'each time, so the comparison is like for like. **850 hPa** is roughly 1.5 km above sea '
          'level.',
    source='Efron and Tibshirani (1994) for the bootstrap method.',
    ask='"Why resample in pairs?" Because some test windows are simply harder than others. Resampling '
        'both forecasts on the same windows cancels out that shared difficulty and isolates the '
        'difference between the two methods, which is the quantity of interest.')

# ---------------------------------------------------------------- results
add('E40', 'Section', 'Section 3', 'Section 3 - Results and discussion, as a whole',
    'Six subsections: the storm track (3.1), how far the simulated rainfall is displaced (3.2), the '
    'controlled perfect-model experiment (3.3), the real test against satellite observations (3.4), '
    'how much the result depends on the amount of training data (3.5), and the discussion (3.6).',
    'The order is itself an argument. Position error is established first, in 3.1 and 3.2, so that by '
    'the time the network results arrive in 3.3 and 3.4 the reader already knows that the dominant '
    'error - the storm being in the wrong place by 302 km in the control run - is one that no amount '
    'of post-processing can repair. Presented the other way round, the network results would look '
    'like an unexplained disappointment.')

add('E41', 'Paragraph', 'Section 3.1', 'How far the simulated storm drifted from the real one',
    'The simulations get the storm\'s structure broadly right but put it in the wrong place, and the '
    'error grows with time. The control run (CNTL, no data assimilation) drifts progressively west '
    'and south of the observed track: its daily mean error is 51 km on the first day, 24 October '
    '2019, and reaches 263 km by the seventh day, 30 October, averaging 148 km across the whole '
    'simulation. The data-assimilation run (DA) stays between 49 km and 111 km throughout and '
    'averages 85 km - a 42 per cent reduction. Over the held-out period alone, 28 to 31 October, the '
    'gap is wider still: 233 km for CNTL against 106 km for DA, a 54 per cent reduction.',
    'This is the first of three independent measurements of what data assimilation buys, and it also '
    'establishes the paper\'s central explanation. The storm is not badly simulated; it is '
    'mislocated. Everything in Section 3.4 follows from that, because a neural network correcting '
    'rainfall never sees where the storm really is and therefore cannot know it is in the wrong '
    'place.',
    terms='**CNTL** is the control simulation, run without assimilation. **DA** is the same simulation '
          'with data assimilation applied to its starting conditions. **Track error** is the '
          'great-circle distance between the simulated storm centre and the observed one at the same '
          'moment.',
    source='Produced by our own storm tracker, which follows the pressure minimum at the 850 hPa '
           'level, compared against IBTrACS (the International Best Track Archive for Climate '
           'Stewardship) observed positions. Shown in Figure 4.')

add('E42', 'Paragraph', 'Section 3.2', 'Measuring the displacement of the rain itself',
    'Agreement between simulated and observed rainfall decays in step with the growing track error. '
    'Averaged over the first, middle and final thirds of the 24-31 October run, the spatial '
    'correlation with the satellite observations falls from 0.54 to 0.34 to 0.00 for CNTL, and from '
    '0.57 to 0.45 to 0.21 for DA. The shift analysis then identifies the cause directly. Over the '
    'held-out window, sliding the CNTL rainfall 302 km - 298 km east and 50 km north - lifts its '
    'correlation with the observations from 0.02 to 0.49. Doing the same for DA requires only 106 km '
    '(66 km east, 83 km south) and lifts it from 0.23 to 0.57. Assimilation therefore cuts the '
    'displacement of the rainfall field by 65 per cent, and once that displacement is removed the two '
    'runs reach a similar correlation.',
    'The last point is the one that matters most: the two simulations produce similarly realistic '
    'rainfall and differ mainly in where they put it. A correlation of 0.00 for CNTL in the final '
    'third sounds like a complete failure of the simulation, but a shifted correlation of 0.49 shows '
    'the rain was there all along, 302 km away. That is precisely the error a post-processor cannot '
    'fix, and it is why the paper concludes that assimilation is the larger lever.',
    terms='**Spatial correlation** measures whether two rainfall maps have the same pattern, '
          'regardless of amounts, on a scale from -1 to +1, where 0 means no relationship. The '
          '**shift scan** slides one map over the other in every direction, 2401 combinations in '
          'total, and records which displacement produces the best match.',
    source='Full-resolution shift scan over the 24 held-out windows; Figure 5, panels b and c.',
    ask='"Could this be a timing error instead - the storm arriving late rather than being in the '
        'wrong place?" The paper tests this explicitly. A raw lag correlation for DA does peak three '
        'windows late, which would suggest a timing problem, but once the spatial shift is applied '
        'the peak moves to within one window of zero lag. For a storm travelling across the domain, '
        'displacement and delay are geometrically confounded - being 100 km behind and being 9 hours '
        'late look the same - so the spatial correction resolves it.')

add('E43', 'Paragraph', 'Section 3.3, paragraph 1', 'Experiment A - the network does learn, and more so further ahead',
    'In the controlled experiment, where the target is the simulation\'s own future rainfall, skill '
    'relative to persistence grows steadily with how far ahead the forecast reaches. Going from a 3 '
    'hour to a 12 hour lead on the CNTL run, simple persistence degrades by 77 per cent (from 6.40 to '
    '11.34 mm per 3 hours), advected persistence by 83 per cent (5.85 to 10.70), but the network by '
    'only 61 per cent (5.16 to 8.29). Against advected persistence the network is significantly '
    'better at 9 and 12 hours on CNTL and at 12 hours on DA; at 3 hours the margin is marginal on '
    'CNTL and absent on DA. Against plain persistence it wins significantly in seven of the eight '
    'lead-and-experiment combinations.',
    'The differing decay rates are the actual evidence, and they are more convincing than any single '
    'score. A network that was merely copying its persistence anchor forward would degrade at exactly '
    'the same rate as persistence. Degrading more slowly - 61 per cent against 83 per cent - means it '
    'is drawing on something else, namely the simulated winds, temperature and humidity. That is the '
    'cleanest positive result in the paper.',
    terms='**mm per 3 hours** is the unit throughout: millimetres of rain accumulated in one '
          'three-hour window. **Lead time** is how far ahead the forecast reaches. "Significantly '
          'better" has a precise meaning here - the 95 per cent bootstrap range for the improvement '
          'excludes zero.',
    source='Table 3 and Figure 3.',
    ask='"Would a bigger ensemble make the 3 hour result significant too?" The paper tested exactly '
        'this and reports the answer honestly. Averaging 1, 2, 4, 8 and 12 independently trained '
        'networks gives CNTL errors of 5.759, 5.157, 5.214, 5.250 and 5.176 mm per 3 hours - flat '
        'beyond two members. The 12-member improvement over advected persistence, a range of 0.02 to '
        '1.28, excludes zero by less than the roughly plus or minus 0.07 variation between one '
        'ensemble and another. So the paper declines to claim it.')

add('E44', 'Paragraph', 'Section 3.3, paragraph 2', 'What actually drives performance: data, not architecture',
    'Three findings. First, rainfall history is the decisive input: a network given only the '
    'atmospheric state scores 8.52 mm per 3 hours, and adding the recent rainfall cuts that by 26 per '
    'cent to 6.30 while bringing the frequency bias from 1.28 down to 1.06. Second, the two-head '
    'design leaves the error almost unchanged but brings frequency bias to exactly 1.00 and reduces '
    'mean absolute error from 1.178 to 1.139. Third, and most importantly, across eleven tested '
    'configurations the single largest gain came from pooling the CNTL and DA examples together, '
    'which doubles the training set and cut the cross-validated CNTL error from 5.557 to 4.876 mm per '
    '3 hours. The same ordering holds against satellite observations on the held-out window, where '
    'joint training beats single-experiment training by 0.35 mm (8.912 against 9.259) with CNTL '
    'inputs and 0.27 mm (5.517 against 5.789) with DA inputs.',
    'This paragraph is why the paper recommends collecting more data rather than building a bigger '
    'model. The largest improvement available came from simply doubling the number of training '
    'examples. Listing the changes that failed - adding perturbation pressure as an input, flip '
    'augmentation, a shrinkage penalty, a single-head variant, and selecting checkpoints by a '
    'different criterion - is deliberate: it shows the architecture search was genuine and that '
    'negative outcomes were recorded rather than quietly dropped.',
    terms='**Mean absolute error (MAE)** averages the size of the errors without squaring them, so it '
          'is less dominated by a few large misses than RMSE. **Flip augmentation** means mirroring '
          'the training images to create extra examples. **Ablation** means removing one component at '
          'a time to see how much it contributed.',
    source='Tables 4 and 5.')

add('E45', 'Paragraph', 'Section 3.4, paragraph 1', 'Experiment B - what cross-validation chose',
    'Applying the selection rule that had been fixed in code beforehand, cross-validation picked '
    'observed rainfall history for the transformer and combined history for the U-Net. With observed '
    'history available, both architectures essentially tie with advected satellite persistence: 2.978 '
    'and 2.968 mm per 3 hours against persistence\'s 2.968. Using only the simulation\'s own rainfall '
    'history - the configuration that could actually be run in real time - the transformer is far '
    'more accurate than the U-Net, 6.093 against 10.591 mm per 3 hours, although that gap is inflated '
    'by a U-Net training collapse on the smallest fold.',
    'The rule was written before any of these numbers existed, which is stated so the reader knows '
    'the configuration was not chosen after the fact to look good. Flagging the U-Net collapse is an '
    'honesty measure working against the paper\'s own preferred model: without that sentence the '
    'transformer\'s advantage would appear larger than it really is.',
    source='Table 6.',
    ask='"Why does the best configuration tie with a trivial baseline?" Because at a 3 hour lead, '
        'simply sliding the observed rain forward along its motion is genuinely hard to beat - the '
        'atmosphere has not had time to do anything else. This is consistent with decades of '
        'operational nowcasting experience, and it is discussed in Section 3.6.')

add('E46', 'Paragraph', 'Section 3.4, paragraph 2', 'The headline negative result',
    'On the held-out window, 28 to 31 October 2019, the operationally realistic transformer roughly '
    'halves the error of the raw simulation: from 10.81 to 5.51 mm per 3 hours with CNTL inputs, and '
    'from 8.80 to 4.47 with DA inputs. The paragraph then dismantles that achievement. A forecast of '
    'zero rain everywhere scores 5.33 - better than the raw simulation, and statistically '
    'indistinguishable from the CNTL-input transformer. Blurring and rescaling the simulated rainfall, '
    'with no learning at all, scores 5.29 with CNTL inputs and 4.67 with DA inputs. Against that '
    'blurred baseline the transformer is significantly worse with CNTL inputs and significantly '
    'better with DA inputs - but the favourable case does not hold up across folds. The transformer '
    'does clearly beat the U-Net, by 0.50 to 1.03 mm with CNTL inputs and 0.45 to 0.80 with DA.',
    'This is the result the paper exists to report. A study that stopped at "the network halves the '
    'error of raw WRF" would be publishing a real-sounding number that means almost nothing, and the '
    'zero-rain forecast is what proves it. An empty map carries no information whatsoever, so any '
    'score it can win is not measuring forecast quality. Noting that the one favourable comparison '
    'fails to replicate across folds prevents it from being overclaimed.',
    source='Tables 7 and 8; the cross-fold check is Section 3.5.',
    ask='"Is this not simply a failed study?" No. The finding that point-wise error improvements for '
        'displaced cyclone rainfall are mostly smoothing is useful and transfers to any similar work. '
        'And a genuine gain does survive - in rainfall structure and rain area - it is just narrower '
        'than the raw error numbers suggested.')

add('E47', 'Paragraph', 'Section 3.4, paragraph 3', 'What the networks genuinely do better',
    'Against the blurred baseline, both networks with both input sets are significantly closer to an '
    'unbiased 1 mm rain area and significantly better in FSS at a 5-cell neighbourhood, with no '
    'significant difference in critical success index. The reason is visible in the maps: blurring '
    'removes the displaced intensity peaks but spreads light rain over far too wide an area, giving '
    'frequency biases of 1.43 for DA and 1.90 for CNTL, and flattening the heavy-rain core to a '
    'maximum of just 20 mm. The networks instead keep a compact rain shield with a realistic intense '
    'centre. At the 5 mm threshold with DA inputs, the transformer\'s success ratio is 0.61 against '
    '0.37 for blurred WRF, at only slightly lower detection (0.44 against 0.48). The networks do '
    'under-forecast the heavy-rain area, with 5 mm frequency biases of 0.71 for the transformer and '
    '0.63 for the U-Net.',
    'This is the paper\'s surviving positive claim, and it is deliberately narrow: structure and rain '
    'area, not point-wise error. A frequency bias of 1.90 means the blurred forecast rains over '
    'nearly twice the area it should, which would be obvious and unhelpful to a forecaster even '
    'though its RMSE looks fine. Reporting the networks\' own weakness - under-forecasting heavy rain '
    'at 0.71 and 0.63 - in the same paragraph keeps the claim balanced.',
    terms='**FSS** is the Fractions Skill Score; a 5-cell neighbourhood is about 83 km across. '
          '**Critical success index (CSI)** combines hits, misses and false alarms into a single '
          'score. **Success ratio** is the fraction of forecast rain events that were real; '
          '**detection** (probability of detection) is the fraction of real events the forecast '
          'caught. Raising one usually lowers the other.',
    source='Table 8, Figures 6 and 8.')

add('E48', 'Paragraph', 'Section 3.4, paragraph 4', 'The useful scale, and where the method breaks down',
    'Measured by FSS, forecasts built on the DA run become usefully skilful for 5 mm rain at a '
    'neighbourhood of about 50 km, whereas raw and blurred WRF need about 150 km to reach the same '
    'standard. With CNTL inputs nothing based on the simulation is useful for 5 mm rain below about '
    '400 km. The paragraph closes with a failure: in the final window, 2100 UTC on 30 October to 0000 '
    'UTC on 31 October 2019, the storm leaves the regime the networks were trained on. The CNTL storm '
    'has drifted onto the western edge of the domain, the DA field contains a second circulation in '
    'the southeast consistent with the position of the concurrent cyclone Maha, and the transformer '
    'responds by spreading light rain between the two.',
    'The 50 km against 150 km comparison is the most practically meaningful number in the paper, '
    'because it is expressed as a distance a forecaster can act on rather than an abstract error '
    'score. The failure case is included rather than omitted, and crucially it has a physical '
    'explanation drawn from Section 2.1 - Maha was genuinely there from 30 October - so it reads as '
    'a known limitation rather than an unexplained defect.',
    source='Figures 9 and 7.')

add('E49', 'Paragraph', 'Section 3.5', 'How much the result depends on the amount of training data',
    'Cross-validation shows the correction is strongly limited by data volume. With only 18 training '
    'examples, both networks using simulated rainfall history are less accurate than the raw '
    'simulation they are supposed to be improving. With 26 to 40 examples the transformer closes to '
    'within 0.03 to 0.61 mm per 3 hours of the blurred baseline, and passes it on one fold, while the '
    'U-Net remains up to 1.3 mm worse with CNTL inputs. Across all eight fold-and-input combinations '
    'the transformer beats blurred WRF only once and the U-Net twice, so the held-out advantage of '
    'the DA-input transformer is not robust. Crucially, the curve is still improving at the largest '
    'training size tested.',
    'This subsection does two jobs, and the first is uncomfortable. It withdraws the one favourable '
    'held-out comparison reported in Section 3.4, by showing it does not replicate. That is the '
    'honest thing to do and most papers would not do it. The second job is constructive: because '
    'skill was still rising at 40 examples, the obvious next step is more data rather than a larger '
    'network, which is exactly what the conclusion recommends.',
    source='Figure 10.')

add('E50', 'Paragraph', 'Section 3.6, paragraph 1', 'Why an empty forecast is the most instructive benchmark',
    'The zero-rain forecast beats the raw simulation because a realistic storm placed 300 km from '
    'where it actually was gets penalised at both locations - once for the rain it missed and once '
    'for the rain it invented - whereas an empty field is penalised only once. It follows that any '
    'method which reduces rainfall amplitude or spreads it out will lower RMSE, including a neural '
    'network trained with a squared-error objective. The claims that survive comparison against '
    'blurred WRF are therefore about heavy-rain structure and rain area, measured with neighbourhood '
    'and categorical scores. The paragraph ends with a recommendation to the field: learned '
    'post-processing of cyclone rainfall should routinely be benchmarked against a smoothed, '
    'rescaled forecast and against a zero forecast.',
    'That final recommendation is the most transferable thing in the paper. It applies beyond Kyarr, '
    'beyond this network and beyond the Arabian Sea: anyone publishing a machine-learning rainfall '
    'correction for a displaced storm should run these two cost-free checks before claiming an '
    'improvement. A reader who takes nothing else from the paper should take this.')

add('E51', 'Paragraph', 'Section 3.6, paragraph 2', 'Assimilation is the bigger lever',
    'The networks improve the forecast by concentrating rainfall rather than spreading it, but they '
    'cannot relocate the storm - a network given only the simulation\'s rainfall history never sees '
    'an observed storm position, so it has no way of knowing the storm is 302 km from where it should '
    'be. Where the simulation is displaced that far, as in CNTL, learned correction adds little. '
    'Three independent measurements agree that assimilation helps far more: mean track error falls 42 '
    'per cent (54 per cent over the held-out window), rainfall displacement falls 65 per cent, and DA '
    'inputs beat CNTL inputs for every network, every score and both experiments. Assimilation also '
    'sets the ceiling on what post-processing can achieve, since useful 5 mm skill at 50 km is '
    'reached only from DA inputs.',
    'This is the synthesis the whole paper has been building towards and it answers the third '
    'research question. The phrase "three independent measures agree" is doing real work: any single '
    'one of them could be an artefact of its own method - the tracker, the shift scan, or the '
    'verification scores - but all three being consistent makes the conclusion hard to dismiss.')

add('E52', 'Paragraph', 'Section 3.6, paragraph 3', 'Why observed data wins at short range',
    'Once observed rainfall history is supplied, the simulated atmospheric state adds no detectable '
    'skill at a 3 hour lead. This matches long operational experience: extrapolating observations '
    'dominates at the shortest ranges, while numerical weather prediction gains weight as lead time '
    'increases. Experiment A demonstrates the same crossover inside a single model, which makes a '
    'lead-dependent blend of the two a natural extension.',
    'It explains an awkward result - that the best-scoring configuration merely ties with a trivial '
    'baseline - by connecting it to something the forecasting community has known for decades, rather '
    'than leaving it as an unexplained weakness. It then converts that explanation into a concrete '
    'proposal for future work: weight the network and advected persistence differently depending on '
    'how far ahead you are forecasting.',
    source='Bowler et al. (2006) and Haiden et al. (2011), both describing operational nowcasting '
           'systems that blend extrapolation with model guidance in exactly this way.')

add('E53', 'Paragraph', 'Section 3.6, paragraph 4', 'The limitations, stated by the authors first',
    'Six limitations. All results come from a single cyclone and 52 overlapping examples, so no claim '
    'of generality is made. The 3-hourly output interval limits both the sample size and the shortest '
    'lead that can be tested. The 3 hour margins in Experiment A are marginal. The zero and blurred '
    'benchmarks were introduced after the Experiment B results were already known. Pooled training '
    'means the assimilation comparison in the post-processing experiments is not fully independent. '
    'And the satellite product itself under-detects brief, intense rainfall.',
    'A reviewer will find every one of these. Stating them first costs nothing and demonstrates that '
    'the authors understand the boundaries of their own work - which, paradoxically, makes the claims '
    'inside those boundaries more believable. The admission about when the benchmarks were added is '
    'the one most papers would quietly omit.')

# ---------------------------------------------------------------- conclusion
add('E54', 'Section', 'Section 4', 'Section 4 - the five conclusions',
    'Five numbered findings. One: in the controlled setting the network learns genuine predictive '
    'information from the simulated atmosphere, and its advantage over persistence grows with lead '
    'time, significantly so at 9 to 12 hours. Two: rainfall history is the decisive input, worth a 26 '
    'per cent error reduction, and training-set size limits performance more than architecture does. '
    'Three: against satellite observations, learned correction does not reliably beat smoothing and '
    'rescaling on point-wise error, and a zero-rain forecast outscores the raw simulation. Four: the '
    'correction does significantly improve heavy-rain structure and rain-area bias, reaching useful 5 '
    'mm skill at about 50 km with DA inputs against about 150 km for raw or smoothed WRF, and the '
    'transformer beats a parameter-matched U-Net. Five: data assimilation is the larger and more '
    'reliable improvement, cutting mean track error 42 per cent (148 km to 85 km) and rainfall '
    'displacement 65 per cent (302 km to 106 km).',
    'Each conclusion maps onto exactly one results subsection, and no number appears here that has '
    'not already been shown with its uncertainty. Findings three and five are the ones a reader will '
    'remember, and both are placed where they cannot be skipped. A conclusion that listed only the '
    'favourable findings would contradict the abstract, which is the kind of inconsistency reviewers '
    'notice immediately.')

add('E55', 'Paragraph', 'Section 4, final sentence', 'The proposed next steps',
    'Two specific proposals: hourly output from the same simulations, which would provide about 164 '
    'training examples instead of 52 and allow lead times of 1 to 6 hours instead of 3 to 12; and '
    'additional cyclones, so that the model could be tested by training on all storms but one and '
    'predicting the one left out.',
    'A closing sentence that proposes costed, specific work rather than a vague call for future '
    'research. Both follow directly from Section 3.5, where skill was still improving at the largest '
    'training-set size tested, and both are things the research group can actually do.',
    terms='**Leave-one-storm-out evaluation** means training on every cyclone except one and testing '
          'on the one held back, repeating for each storm. It is the standard way to show a method '
          'generalises beyond the cases it was built on - and it is impossible with only one storm, '
          'which is why this paper makes no generality claim.')

# ---------------------------------------------------------------- back matter
add('E56', 'Back', 'Acknowledgements', 'Acknowledgements',
    'Thanks to NASA GES DISC for the IMERG rainfall data, NOAA NCEI for the IBTrACS track archive, '
    'the India Meteorological Department for the cyclone report, and NCAR for the WRF model itself. '
    'It also records that the network training ran on GPUs provided by Kaggle.',
    'Data providers normally require acknowledgement as a condition of use, so these are obligations '
    'rather than courtesies. Computing resources are conventionally acknowledged too. There is no '
    'funding statement because the work received no funding; if a journal requires an explicit "no '
    'funding" declaration at submission, it can be added then.',
    terms='**GES DISC** is NASA\'s Goddard Earth Sciences Data and Information Services Center. '
          '**NOAA NCEI** is the United States National Centers for Environmental Information. '
          '**NCAR** is the National Center for Atmospheric Research, which develops WRF. **GPU** is a '
          'graphics processing unit, the hardware neural networks are trained on.')

add('E57', 'Back', 'Author contribution', 'Author contribution',
    'Nirmit Pujara: methodology, software, formal analysis, visualisation and writing the original '
    'draft. Nishant Kumar: investigation, validation, and review and editing. Kuvar Satya Singh: '
    'conceptualisation, the WRF simulations, supervision, and review and editing.',
    'Springer journals require this statement, and the role names come from CRediT, a standard '
    'fourteen-role taxonomy used across academic publishing so that contributions are described '
    'consistently between papers. The split here was confirmed by the supervisor before submission.',
    terms='**CRediT** stands for Contributor Roles Taxonomy. **Conceptualisation** is originating the '
          'research idea; **methodology** is designing how the study works; **formal analysis** is '
          'the statistical work; **investigation** is running the experiments; **validation** is '
          'checking the results hold up; **visualisation** is producing the figures.')

add('E58', 'Back', 'Data availability', 'Data availability',
    'The satellite rainfall and track data are publicly available from the sources cited. The WRF '
    'simulations and the processed datasets are available from the corresponding author on reasonable '
    'request.',
    'Journals require a statement of this kind, and the split here is accurate rather than '
    'boilerplate: IMERG and IBTrACS genuinely are public downloads, while the simulations are the '
    'corresponding author\'s own output and are not published anywhere.')

add('E59', 'Back', 'Code availability', 'Code availability',
    'The analysis code and training notebooks are available from the corresponding author on '
    'reasonable request.',
    'This wording was chosen by the supervisor in preference to publishing a public repository link. '
    'It is acceptable to the journal, and a repository can always be added later if a reviewer asks '
    'for one.')

add('E60', 'Back', 'Conflict of interest', 'Conflict of interest',
    'The authors declare no conflicts of interest.',
    'A required declaration in essentially every journal. A conflict would mean a financial or '
    'personal interest that could bias the work - industrial funding, a commercial stake in the '
    'outcome, a patent. None applies here.')

add('E61', 'Back', 'Use of generative AI', 'Declaration on the use of generative AI',
    'The statement records that Claude, an AI assistant made by Anthropic, was used to help develop '
    'and debug the analysis code, check the evaluation protocol, and draft and edit the text. It then '
    'states that all reported numbers and figures were produced by executed code running on the study '
    'data, and that the authors reviewed and edited everything and take full responsibility for the '
    'published content.',
    'Springer and most other publishers now require disclosure when generative AI has been used in '
    'preparing a manuscript, and non-disclosure is what causes problems, not disclosure. The second '
    'sentence is the scientifically important one: no number in this paper was generated by a '
    'language model - every one came from code that ran on the data and can be re-run. The third '
    'sentence reserves authorship and accountability entirely to the human authors, which is what the '
    'publishing guidelines require, since an AI tool cannot be an author.',
    ask='"Does admitting this weaken the paper?" No. The declaration is specific about what the tool '
        'did, and it explicitly separates assistance with code and text from the generation of '
        'results. Undisclosed use is what damages a paper\'s credibility.')

add('E62', 'Back', 'References', 'The reference list',
    'Forty-five references formatted in the Springer author-year style used by Theoretical and '
    'Applied Climatology.',
    'Every entry was taken from its DOI record or its publisher page rather than typed from memory. '
    'An incorrect reference - a wrong year, a wrong volume, a misattributed author - is an easy and '
    'entirely avoidable reason for a reviewer to lose confidence in everything else. The list is '
    'generated automatically from a structured bibliography file by a script, so the formatting is '
    'uniform throughout.',
    terms='A **DOI**, or digital object identifier, is a permanent code identifying a published '
          'document, which resolves to its current web address even if the publisher moves it.')

# ---------------------------------------------------------------- tables
add('E63', 'Table', 'Table 1', 'Table 1 - how the WRF simulations were configured',
    'Thirteen rows giving the model version (WRF-ARW 4.0), the two grids (451 x 377 points at 15 km, '
    'and a moving nest of 221 x 221 points at 3 km), the 51 vertical levels, the source of the '
    'starting and boundary conditions, the start time of 0000 UTC on 24 October 2019, each physics '
    'scheme by name, and the assimilation setup with the observation types it ingests.',
    'A configuration table is the convention in modelling papers and the first thing a specialist '
    'reviewer looks for. Presenting it as a table rather than prose makes it checkable at a glance '
    'and lets another group reproduce the simulation.',
    terms='**ARW** is the Advanced Research version of WRF. **FNL** is the "final" global analysis '
          'issued by the United States National Centers for Environmental Prediction (NCEP), used '
          'here to supply the starting state and the conditions at the edges of the domain. '
          '**3DVAR** is three-dimensional variational assimilation. **CV7** is a particular option '
          'controlling how background errors are represented. **AMSU-A**, **MHS** and **ATMS** are '
          'three satellite sounding instruments. **PREPBUFR** is the standard format in which '
          'conventional weather observations are distributed.',
    source='Ashok and Singh (2025).')

add('E64', 'Table', 'Table 2', 'Table 2 - the model output actually used',
    'Eight rows: the period covered (0000 UTC 24 October to 0000 UTC 31 October 2019, 168 hours), the '
    '3-hourly output interval giving 57 time levels and 56 rainfall increments, the grid (68 x 102 '
    'points at about 16.5 km over 58.1-73.8 degrees East and 12.0-22.0 degrees North), the ten '
    'pressure levels from 1000 down to 100 hPa, the two experiments, which variables became model '
    'inputs, and how the rainfall was processed.',
    'It separates what the simulation produced from what this study used, which are not the same '
    'thing. The row recording that perturbation pressure was tested as a network input, rejected, but '
    'still used for storm tracking documents a decision that would otherwise look inconsistent - the '
    'field appears in the methods twice, in different roles.')

add('E65', 'Table', 'Table 3', 'Table 3 - error by lead time, with uncertainty ranges',
    'For each experiment (CNTL and DA) and each lead time (3, 6, 9 and 12 hours): the number of test '
    'windows available, the error of both persistence baselines, the error of the network, and 95 per '
    'cent bootstrap ranges for the improvement over each baseline. Ranges printed in bold are those '
    'that exclude zero.',
    'This table carries the main result of Experiment A. Reporting ranges rather than single numbers '
    'is what allows the paper to distinguish a real margin from noise, and the bold convention lets a '
    'reader see at a glance which of the eight comparisons are solid without doing any arithmetic.',
    ask='"Why does the number of test windows fall from 24 to 21 as the lead increases?" A longer '
        'lead needs a target further into the future, and the record ends on 31 October, so fewer '
        'windows have a valid target. The column is shown explicitly so the reader can see this '
        'rather than wonder about it.')

add('E66', 'Table', 'Table 4', 'Table 4 - the ablation study',
    'Held-out performance for the full model and for versions with components removed, reporting RMSE '
    'as a mean plus or minus a standard deviation over three random initialisations, alongside mean '
    'absolute error, correlation, critical success index and frequency bias at the 1 mm threshold.',
    'An ablation study shows which parts of a design actually earn their place. The '
    'seed-to-seed standard deviation is reported for a specific reason: with only 52 training '
    'examples, the difference between two design variants can easily be smaller than the difference '
    'between two random starting points of the same variant. Without that column a reader could not '
    'tell which differences are meaningful.',
    terms='A **seed** is the random number used to initialise the network; different seeds give '
          'slightly different models from identical data.')

add('E67', 'Table', 'Table 5', 'Table 5 - Experiment A cross-validation',
    'Mean error over the four folds for eleven configurations, the improvement over simple '
    'persistence, and the number of folds each configuration won.',
    'The fold-win count exists because a mean can be carried by a single good fold. A configuration '
    'that improves the average but wins only one fold out of four has not demonstrated anything '
    'reliable, and showing both numbers side by side makes that visible immediately.')

add('E68', 'Table', 'Table 6', 'Table 6 - Experiment B cross-validation',
    'Mean error against the satellite observations over four folds, for each architecture and each '
    'source of rainfall history, with the number of folds in which each configuration beat advected '
    'satellite persistence.',
    'This is the table the pre-committed selection rule was applied to. It is included in full so a '
    'reader can apply the stated rule to these numbers themselves and confirm it produces the '
    'configurations the paper actually went on to use - rather than having to take that on trust.')

add('E69', 'Table', 'Table 7', 'Table 7 - held-out scores against the satellite observations',
    'Every forecast scored on the same 24 held-out windows: RMSE, bias, correlation, critical success '
    'index, frequency bias, and FSS at two neighbourhood sizes. Baselines and networks appear in one '
    'table, grouped by which simulation provided the inputs.',
    'Putting baselines and networks in a single table is the whole point. The zero-forecast row '
    'sitting at 5.331, above the raw WRF rows at 10.813 and 8.797, is the paper\'s central '
    'observation, and seeing those three numbers in one column is far more convincing than reading a '
    'paragraph that describes them.')

add('E70', 'Table', 'Table 8', 'Table 8 - bootstrap ranges against the blurred baseline',
    'For each network and each input set, the 95 per cent paired-bootstrap range of its improvement '
    'over blurred WRF, across four measures: RMSE, critical success index, distance of the frequency '
    'bias from one, and FSS. Bold marks ranges favouring the network, italic marks ranges favouring '
    'the baseline.',
    'This is the table that decides which claims survive into the abstract. The result is genuinely '
    'mixed - significantly better on FSS and frequency bias, no different on CSI, and sometimes '
    'significantly worse on RMSE - and that mixture is exactly why the paper restricts its claims to '
    'structure and rain area. A single summary number would have hidden this.',
    ask='"Why report the distance of frequency bias from 1 rather than frequency bias itself?" '
        'Because frequency bias is best at 1, not at 0 - both 0.5 and 2.0 are wrong, in opposite '
        'directions. The quantity that should be minimised is therefore how far it sits from 1. '
        'Comparing raw frequency bias would reward a forecast for being wrong in a convenient '
        'direction.')

add('E71', 'Table', 'Table 9', 'Table 9 - training and evaluation settings',
    'Every hyper-parameter and protocol setting collected in one place: the input sequence length, '
    'both architectures and their parameter counts, the optimiser and its learning rate and weight '
    'decay, the schedule, batch size and crop size, dropout and gradient clipping, the wet threshold, '
    'the checkpoint rule, ensemble sizes, fold definitions, bootstrap settings and the hardware used.',
    'Reproducibility. Someone attempting to repeat this study should not have to reconstruct these '
    'values from six paragraphs of prose, and a reviewer checking whether the method is sound should '
    'be able to see the whole configuration at once.',
    terms='A **hyper-parameter** is a setting chosen by the researcher before training, as opposed to '
          'a parameter the network learns by itself.')

# ---------------------------------------------------------------- figures
add('E72', 'Figure', 'Figure 1', 'Figure 1 - the study area and the observed storm',
    'Satellite rainfall accumulated across the whole study period, 0000 UTC 24 October to 0000 UTC 31 '
    'October 2019, shown as shading. The observed best track of Kyarr is drawn in red over exactly '
    'the same seven days, with open '
    'circles marking 0000 UTC on each date so the storm\'s progress can be followed day by day. The '
    'dashed box marks the region of model output analysed.',
    'It orients the reader before any result is presented: where the storm went, how much rain fell '
    'and over what area, and what region the rest of the paper is talking about. The daily markers '
    'let a reader connect the picture to the dates quoted throughout Section 3.',
    source='Colours follow the supervisor\'s established convention, in which observations are drawn '
           'in red. The IBTrACS record itself runs from 22 October to 3 November 2019, but only '
           '24-31 October is plotted: the simulations do not exist outside those seven days and the '
           'rainfall shading covers only them, so a longer track would mix two periods in one picture.',
    ask='"Why does the track stop on 31 October when the storm lasted into November?" Because the '
        'study does. Both WRF runs begin at 0000 UTC on 24 October and end at 0000 UTC on 31 October, '
        'and the shaded rainfall is summed over exactly that window. Kyarr continued west until 3 '
        'November, but none of that period is simulated, verified or discussed anywhere in the paper.')

add('E73', 'Figure', 'Figure 2', 'Figure 2 - the network architecture',
    'A schematic of how data flows through the network. For each of four input times, the atmospheric '
    'state and the rainfall history are encoded separately, then merged and reduced in resolution. A '
    'transformer then compares the four times at every grid cell. Two output heads produce rain '
    'occurrence and a correction to the most recent rainfall field.',
    'An architecture described only in words is difficult to follow, and the figure makes the one '
    'unusual design choice immediately visible: the transformer attends across time at each location, '
    'not across space. That is the decision most likely to be questioned by a machine-learning '
    'reviewer, so it is better shown than buried in a sentence.')

add('E74', 'Figure', 'Figure 3', 'Figure 3 - skill against lead time',
    'Panels (a) and (b) plot the error of the network and of both persistence baselines against lead '
    'time, for CNTL and DA inputs. Panels (c) and (d) plot the network\'s improvement over advected '
    'persistence with 95 per cent bootstrap ranges, with filled markers where the range excludes '
    'zero.',
    'The diverging slopes in the upper panels are the visual evidence that the network is using the '
    'simulated atmosphere: its line rises more slowly than the persistence lines. The lower panels '
    'are the honest companion to that impression, showing that the margin is only statistically solid '
    'at the longer leads of 9 and 12 hours.',
    source='The same numbers appear in Table 3.')

add('E75', 'Figure', 'Figure 4', 'Figure 4 - the storm track and the track error',
    'Panel (a) overlays the observed best track with the simulated storm centres from CNTL and DA, '
    'tracked from 0000 UTC on 24 October to 0000 UTC on 31 October 2019, with open markers at 0000 '
    'UTC each day. Panel (b) plots the track error in kilometres against the hour of the simulation, '
    'with the held-out period shaded.',
    'This figure carries the paper\'s explanatory claim. A reader who sees the CNTL track running '
    'progressively west of the observed one understands immediately why its rainfall correlation '
    'falls to 0.00 by the final third of the run, and why no post-processor could repair it.',
    source='Colours follow the supervisor\'s convention: observations in red, CNTL in black, DA in '
           'green.')

add('E76', 'Figure', 'Figure 5', 'Figure 5 - rainfall agreement and the shift scan',
    'Four panels. Panel (a) plots the spatial correlation between simulated and observed 3-hourly '
    'rainfall against the hour of the simulation, now carrying the corresponding date under each '
    'tick, with the mean for each third of the run marked and the held-out window shaded. Panel (b) '
    'shows the IMERG rainfall actually observed over that held-out window. Panels (c) and (d) show '
    'the mean correlation over the same window as a function of how far the simulated rainfall is '
    'shifted, with a cross at zero shift and a circle at the best-matching displacement. The period, '
    '28 to 31 October 2019, is stamped on each of panels (b), (c) and (d).',
    'Panels (c) and (d) are what turn the displacement argument from an assertion into a measurement. '
    'Both optima are sharp peaks lying well inside the searched area, which is what makes the 302 km '
    'and 106 km figures trustworthy: had the best match sat at the edge of the search, the true '
    'displacement could have been larger and the numbers would be lower bounds rather than estimates. '
    'Panel (b) was added so the two shift maps can be read against the rainfall they were computed '
    'from, and the dates make explicit that all three lower panels describe the same three days '
    'rather than the whole simulation.')

add('E77', 'Figure', 'Figure 6', 'Figure 6 - rainfall maps for a single three-hour window',
    'Six panels for the window 0000 to 0300 UTC on 28 October 2019: the satellite observations, raw '
    'WRF, blurred WRF, advected satellite persistence, and the two networks. Every panel covers the '
    'same three hours, and each heading gives that panel\'s FSS at a 5-cell neighbourhood and its '
    'maximum accumulation.',
    'This is where the scores become visible. Blurred WRF has a perfectly respectable RMSE and an '
    'obviously unusable map - light rain smeared across a wide area with the heavy core flattened to '
    'a 20 mm maximum. One glance makes the paper\'s argument more effectively than a paragraph can, '
    'which is why the figure is placed immediately after the discussion of those scores.',
    source='The window was not chosen by eye. A rule fixed in advance selected it: maximise the peak '
           'rainfall of the weakest panel, subject to every panel\'s peak lying at least six grid '
           'cells from the edge of the domain. Stating the rule prevents any suspicion of '
           'cherry-picking a flattering case.',
    ask='"Why these particular six panels?" The supervisor asked for a time-matched comparison '
        'covering the observations, both simulations and the network outputs. Every panel shares a '
        'single accumulation window, which the caption states explicitly.')

add('E78', 'Figure', 'Figure 7', 'Figure 7 - the final window, where the method breaks down',
    'The same six panels for 2100 UTC on 30 October to 0000 UTC on 31 October 2019, the last window '
    'in the held-out period. The CNTL storm has reached the western edge of the domain, the DA field '
    'contains a second circulation to the southeast, and the transformer spreads rain between the '
    'two.',
    'Including a failure case is a deliberate choice, and the second circulation is the reason it '
    'works as one. It is consistent in position with Maha, the second cyclone that was genuinely '
    'present over the Arabian Sea from 30 October 2019 and which was introduced back in Section 2.1. '
    'The failure therefore has a physical explanation rather than appearing as an unexplained defect '
    'in the method.')

add('E79', 'Figure', 'Figure 8', 'Figure 8 - performance diagrams',
    'Two performance diagrams, at the 1 mm and 5 mm thresholds. Curved contours show the critical '
    'success index and dashed lines through the origin show frequency bias, so a point\'s position '
    'encodes four scores at once. Whiskers give 95 per cent bootstrap ranges on detection and success '
    'ratio. Open markers use CNTL inputs, filled markers DA inputs.',
    'A performance diagram puts probability of detection, success ratio, critical success index and '
    'frequency bias on a single pair of axes. It is the clearest way to show that the networks gain '
    'in success ratio - 0.61 against 0.37 at 5 mm with DA inputs - while giving up a little detection '
    '(0.44 against 0.48). A four-column table shows the same numbers but hides the trade-off.',
    source='The diagram format is from Roebber (2009).')

add('E80', 'Figure', 'Figure 9', 'Figure 9 - skill against neighbourhood size',
    'FSS plotted against the width of the neighbourhood, at the 1 mm and 5 mm thresholds, for CNTL '
    'inputs on the left and DA inputs on the right. A grey line marks the threshold above which skill '
    'counts as useful - 0.56 at 1 mm and 0.52 at 5 mm.',
    'This figure produces the single most practically useful number in the paper: the scale at which '
    'a forecast becomes trustworthy, about 50 km from DA inputs against about 150 km for raw or '
    'blurred WRF. Expressing skill as a distance is far more meaningful to a working forecaster than '
    'an error in millimetres, because it answers the question "how precisely can I believe this?"',
    terms='The useful-skill threshold is not an arbitrary round number: it is calculated as 0.5 plus '
          'half the observed base rate, which is the FSS a forecast would reach by chance given how '
          'often it actually rained.')

add('E81', 'Figure', 'Figure 10', 'Figure 10 - skill against the amount of training data',
    'Cross-validated error plotted against the number of training examples available in each fold, '
    'for CNTL inputs in panel (a) and DA inputs in panel (b). The networks use simulated rainfall '
    'history, and the blurred baseline is refitted separately on each fold. Values that would fall '
    'off the top of the axis are marked with triangles and labelled with their value.',
    'This figure supports the recommendation that closes the paper. The curve is still falling at 40 '
    'training examples, the largest size available, which is the evidence that the limit is the '
    'amount of data rather than the capacity of the model - and therefore that hourly output or more '
    'storms would help, while a bigger network would not. Marking the off-scale values rather than '
    'silently clipping them keeps the figure honest about the cases where the networks did badly.')
