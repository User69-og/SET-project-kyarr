"""Line-by-line walkthroughs: every column and every row of every table, every panel and axis of
every figure, every symbol of every equation.

DETAIL maps a tag to a list of (label, explanation) pairs, rendered under "Line by line" in the
explanation document. Imported by build_explanations.py.
"""

DETAIL = {}

# ============================================================== TABLES
DETAIL['E63'] = [   # Table 1 - WRF configuration
 ('Column 1, "Setting"', 'The name of one choice that had to be made before the simulation could '
  'run. There are thirteen of them.'),
 ('Column 2, "Value"', 'What that choice was set to.'),
 ('Row 1 - Model', 'Advanced Research WRF (ARW) version 4.0. WRF comes in two flavours; ARW is the '
  'research one, as opposed to the version used for operational forecasting at some agencies. '
  'Version 4.0 was released in 2018.'),
 ('Row 2 - Domains', 'D1 is 451 x 377 grid points with 15 km between points, which covers roughly '
  '6800 by 5700 km - most of the Indian Ocean and surrounding land. D2 is a smaller, finer grid of '
  '221 x 221 points at 3 km spacing, about 660 km across, which moves with the storm so the fine '
  'detail follows the cyclone. The data used in this paper come from D1.'),
 ('Row 3 - Vertical levels', '51 layers stacked from the sea surface to the top of the model '
  'atmosphere. More layers means a better-resolved vertical structure, which matters for a cyclone '
  'because its warm core and outflow sit at different heights.'),
 ('Row 4 - Initial and boundary conditions', 'The simulation needs to know the state of the whole '
  'atmosphere when it starts, and what is happening at the edges of its domain as it runs. Both '
  'come from the NCEP FNL global analysis at 1 degree by 1 degree resolution, roughly 110 km. The '
  'edges are refreshed every 6 hours so that weather can flow into the domain correctly.'),
 ('Row 5 - Initial time', '0000 UTC on 24 October 2019. This is the moment both runs begin, and the '
  'only moment at which the DA run differs from the control run.'),
 ('Row 6 - Cumulus', 'The Kain-Fritsch scheme. Thunderstorm updraughts are only a few kilometres '
  'wide, too small for a 15 km grid to resolve, so a cumulus scheme estimates their combined effect '
  'instead. It is switched off in D2 because at 3 km the model can represent those updraughts '
  'directly, and running both would double-count the rainfall.'),
 ('Row 7 - Microphysics', 'The Goddard scheme, which tracks the water in a cloud as separate '
  'categories - vapour, cloud droplets, rain, ice, snow, graupel - and the conversions between them. '
  'This is what actually produces the rainfall the paper is about.'),
 ('Row 8 - Boundary layer', 'The Yonsei University (YSU) scheme, which handles turbulent mixing in '
  'the lowest kilometre or so of the atmosphere, where the storm draws its heat and moisture from '
  'the sea.'),
 ('Row 9 - Radiation', 'RRTM for long-wave radiation (heat the Earth and clouds emit) and the '
  'Dudhia scheme for short-wave (incoming sunlight). Together they drive the heating and cooling '
  'that shapes the atmosphere.'),
 ('Row 10 - Land surface', 'The Noah land surface model, which computes soil temperature and '
  'moisture and the exchange of heat and water with the air above. Kyarr stayed over water, so this '
  'mattered only at the edges of the domain.'),
 ('Row 11 - Air-sea flux', 'ISFTCFLX option 1, which sets how heat and moisture pass from the sea '
  'into the storm at high wind speeds. The published study notes this choice significantly affects '
  'simulated intensity, because a tropical cyclone is powered by that transfer.'),
 ('Row 12 - Assimilation (DA run)', 'The DA run uses WRFDA 3DVAR applied once, at the initial time. '
  '"Regional background error statistics, CV7 option" describes how the method weighs its first '
  'guess against the observations; those statistics were computed from model data spanning 1 '
  'October to 30 November 2019 using the NMC method, which infers typical error structures by '
  'comparing forecasts of different lengths that are valid at the same moment.'),
 ('Row 13 - Assimilated observations', 'What was fed in: conventional reports distributed in NCEP '
  'PREPBUFR format (weather balloons and pilot reports aloft, SYNOP and METAR stations on land, and '
  'ships and buoys at sea), surface winds from scatterometer satellites, and microwave radiances '
  'from the AMSU-A, MHS and ATMS instruments, each corrected for its known systematic offset first.'),
]

DETAIL['E64'] = [   # Table 2 - WRF output used
 ('Column 1, "Property"', 'The aspect of the dataset being described.'),
 ('Column 2, "Value"', 'What it is for the files used in this study.'),
 ('Row 1 - Period', '0000 UTC 24 October 2019 to 0000 UTC 31 October 2019, which is 168 hours, or '
  'exactly seven days.'),
 ('Row 2 - Output interval', 'The model wrote out its state every 3 hours. Over 168 hours that '
  'gives 57 snapshots (including both endpoints). Differencing consecutive rainfall totals gives 56 '
  'rainfall windows - one fewer than the number of snapshots, because each window needs two.'),
 ('Row 3 - Domain and grid', '58.1 to 73.8 degrees East, 12.0 to 22.0 degrees North, as 68 rows by '
  '102 columns of points about 16.5 km apart. In distance that is roughly 1700 km east to west and '
  '1100 km north to south.'),
 ('Row 4 - Pressure levels', 'Ten heights, labelled by air pressure: 1000, 950, 850, 700, 600, 500, '
  '400, 300, 200 and 100 hPa. 1000 hPa is just above the sea surface and 100 hPa is near the top of '
  'the weather-bearing atmosphere, about 16 km up. They are closely spaced near the surface and '
  'widely spaced aloft, because that is where the detail matters.'),
 ('Row 5 - Experiments', 'Two: CNTL with no assimilation, and DA with assimilation. Everything else '
  'about them is identical.'),
 ('Row 6 - Model inputs', 'The six channels fed to the neural network at each of the ten levels: u '
  'and v are the eastward and northward wind components, theta-prime is the perturbation potential '
  'temperature, T is temperature, RH is relative humidity, and the validity mask marks which grid '
  'points hold real data (a point below ground, for instance, does not).'),
 ('Row 7 - Other fields', 'Perturbation pressure was available too. It was tested as a network '
  'input and rejected because it improved results in only one of four cross-validation folds, but it '
  'is still used for a different purpose - locating the storm centre, by finding where it is lowest '
  'at the 850 hPa level.'),
 ('Row 8 - Rainfall', 'The model stores rainfall as a running total since the start. Differencing '
  'consecutive totals converts it to the rain that fell in each 3-hour window, which is what the '
  'network predicts and what is verified.'),
]

DETAIL['E65'] = [   # Table 3 - lead time
 ('Column 1, "Exp."', 'Which simulation supplied the inputs: CNTL or DA. The table has four rows '
  'for each, so the two can be compared directly.'),
 ('Column 2, "Lead"', 'How far ahead the forecast reaches: +3, +6, +9 or +12 hours.'),
 ('Column 3, "N"', 'How many test windows were available at that lead. It falls from 24 at +3 h to '
  '21 at +12 h, because a longer lead needs a target further into the future and the record ends on '
  '31 October.'),
 ('Column 4, "Eulerian"', 'The error of the simplest baseline - repeat the last rainfall field '
  'unchanged - in millimetres per 3 hours. Lower is better.'),
 ('Column 5, "Advected"', 'The error of the slightly cleverer baseline, which also slides the last '
  'field along the direction the rain has been moving.'),
 ('Column 6, "Network"', 'The error of the transformer.'),
 ('Columns 7 and 8, "vs Eulerian" and "vs advected"', 'The 95 per cent bootstrap range of the '
  'improvement, computed as the baseline error minus the network error, so a positive number means '
  'the network is better. A range printed in bold does not contain zero, which is the paper\'s '
  'definition of a significant difference. A range such as [-0.18, 1.40] straddles zero and '
  'therefore proves nothing.'),
 ('Rows 1-4, CNTL at +3, +6, +9, +12 h', 'Eulerian persistence degrades from 6.398 to 11.343, '
  'advected from 5.850 to 10.700, and the network from 5.155 to 8.290. Against Eulerian persistence '
  'all four ranges are bold. Against advected persistence, +3 h gives [0.05, 1.28] (just '
  'significant), +6 h gives [-0.18, 1.40] (not significant), +9 h gives [1.23, 2.59] and +12 h '
  'gives [1.67, 3.11] (both clearly significant).'),
 ('Rows 5-8, DA at +3, +6, +9, +12 h', 'Eulerian goes from 5.969 to 9.850, advected from 5.690 to '
  '9.070, the network from 5.807 to 7.558. Note the +3 h row: the network at 5.807 is actually '
  'worse than advected persistence at 5.690, and the range [-0.79, 0.57] confirms there is nothing '
  'in it. Only at +12 h, [0.88, 2.12], is the network significantly better than advected '
  'persistence on DA inputs.'),
 ('What to take from it', 'The network\'s error grows much more slowly with lead time than either '
  'baseline. That widening gap is the evidence it has learned something from the simulated '
  'atmosphere rather than simply repeating the last frame.'),
]

DETAIL['E66'] = [   # Table 4 - ablation
 ('Column 1, "Configuration"', 'Which version of the model the row describes. The rows build up '
  'cumulatively, each adding one component to the one above.'),
 ('Column 2, "RMSE"', 'Root-mean-square error in millimetres per 3 hours, given as a mean plus or '
  'minus the standard deviation across three different random initialisations. The spread matters: '
  'if two configurations differ by less than this, the difference is not real.'),
 ('Column 3, "MAE"', 'Mean absolute error - the average size of the error without squaring it, so '
  'it is less dominated by a few large misses.'),
 ('Column 4, "CC"', 'Correlation with the target; higher is better, 1.0 would be perfect.'),
 ('Column 5, "CSI"', 'Critical success index at the 1 mm threshold, combining hits, misses and '
  'false alarms into one number between 0 and 1.'),
 ('Column 6, "FB"', 'Frequency bias at 1 mm - forecast rain area divided by observed rain area. '
  '1.00 is correct, above 1 means too much area, below 1 too little.'),
 ('Row 1 - Atmospheric state only', 'RMSE 8.520 plus or minus 0.53, MAE 1.562, CC 0.692, CSI 0.418, '
  'FB 1.28. A network shown only winds, temperature and humidity, with no rainfall history at all. '
  'It rains over 28 per cent too much area.'),
 ('Row 2 - Plus rainfall history', 'RMSE 6.298 plus or minus 0.11, MAE 1.178, CC 0.803, CSI 0.517, '
  'FB 1.06. Adding the recent rainfall cuts the error by 26 per cent and nearly fixes the area '
  'bias. This single row is the justification for the paper\'s claim that rainfall history is the '
  'decisive input.'),
 ('Row 3 - Plus two output heads', 'RMSE 6.262 plus or minus 0.48, MAE 1.139, CC 0.779, CSI 0.509, '
  'FB 1.00. The error is unchanged within the seed spread, but the frequency bias becomes exactly 1 '
  'and the mean absolute error improves. The two-head design is kept for those gains, not for RMSE.'),
 ('Row 4 - Eulerian persistence', 'RMSE 6.398, MAE 1.256, CC 0.778, CSI 0.512, FB 0.97. The '
  'reference line. Notice how close the full model is to it at a 3-hour lead - which is exactly why '
  'the paper reports the lead-time dependence rather than a single headline number.'),
]

DETAIL['E67'] = [   # Table 5 - Experiment A cross-validation
 ('Column 1, "Configuration"', 'What was tested. Two baselines first, then two ways of training.'),
 ('Columns 2 and 4, "CNTL" and "DA"', 'Mean RMSE across the four cross-validation folds, in '
  'millimetres per 3 hours, for each set of inputs.'),
 ('Columns 3 and 5, "vs Eulerian"', 'How much better than Eulerian persistence, with the number of '
  'folds won in brackets. "(3/4)" means the configuration beat persistence in three of the four '
  'folds. This matters because a mean can be dragged up by one unusually good fold.'),
 ('Row 1 - Eulerian persistence', '6.582 on CNTL, 6.043 on DA. The reference, so no improvement '
  'column.'),
 ('Row 2 - Advected persistence', '5.911 on CNTL (+0.672, 3 of 4 folds) and 5.328 on DA (+0.715, 3 '
  'of 4). Adding motion helps, reliably but not universally.'),
 ('Row 3 - Single-experiment training', '5.557 on CNTL (+1.026, 3 of 4) and 5.254 on DA (+0.789, 3 '
  'of 4). The network trained on one simulation at a time.'),
 ('Row 4 - Joint CNTL + DA training', '4.876 on CNTL (+1.707, 4 of 4) and 5.230 on DA (+0.813, 3 of '
  '4). Training on both simulations together doubles the number of examples and produces the single '
  'largest improvement in the table, winning every fold on CNTL inputs. This is the direct evidence '
  'for the paper\'s recommendation that more data beats a better model.'),
]

DETAIL['E68'] = [   # Table 6 - Experiment B cross-validation
 ('Column 1, "Model"', 'Which forecast: the three baselines first, then the transformer and the '
  'U-Net.'),
 ('Column 2, "Rain history"', 'Which rainfall the network was allowed to see as input - the '
  'simulation\'s own (WRF), the satellite observations (IMERG), or both. Only WRF would be '
  'available in real time.'),
 ('Columns 3 and 5, "CNTL inputs" and "DA inputs"', 'Mean RMSE against the satellite observations '
  'across four folds, in millimetres per 3 hours, for each set of simulated inputs.'),
 ('Columns 4 and 6, "Won"', 'How many of the four folds that configuration beat advected satellite '
  'persistence in. "0/4" means it never did.'),
 ('Column 7, "Mean"', 'The average of the CNTL and DA columns, which is the number the '
  'pre-committed selection rule was applied to.'),
 ('Rows 1-3 - the baselines', 'Raw WRF scores 10.473 and 8.587 (mean 9.530) - poor, because the '
  'storm is displaced. Satellite persistence scores 3.106 and advected satellite persistence 2.968. '
  'These last two are the same whichever simulation is used, because they do not use the simulation '
  'at all.'),
 ('Rows 4-6 - the transformer', 'With WRF history: 6.490 and 5.695, mean 6.093, winning 0 of 4 '
  'folds against advected persistence either way. With IMERG history: 3.130 and 2.826, mean 2.978, '
  'winning 2 and 3 folds. With both: 3.158 and 2.803, mean 2.981, winning 2 and 4 folds.'),
 ('Rows 7-9 - the U-Net', 'With WRF history: 10.710 and 10.473, mean 10.591, winning nothing - this '
  'is the configuration that collapsed on the smallest fold. With IMERG history: 3.074 and 3.204, '
  'mean 3.139. With both: 2.957 and 2.978, mean 2.968.'),
 ('How the rule resolved', 'For the transformer, IMERG history gave the lowest mean (2.978) and WRF '
  'history was not within 0.01 of it, so IMERG was selected. For the U-Net, both history gave the '
  'lowest mean (2.968), so both was selected. The paper then reports the WRF-history results as '
  'well, because that is the only configuration that could be deployed.'),
]

DETAIL['E69'] = [   # Table 7 - held-out scores
 ('Column 1, "Forecast"', 'Which forecast is being scored. The rows are grouped: three '
  'input-independent baselines first, then everything built on CNTL inputs, then everything built '
  'on DA inputs.'),
 ('Column 2, "RMSE"', 'Root-mean-square error in millimetres per 3 hours over the 24 held-out '
  'windows. Lower is better - but this is precisely the column the paper argues can mislead.'),
 ('Column 3, "CC"', 'Correlation with the observations. The zero forecast has no value here because '
  'a constant field has no correlation.'),
 ('Column 4, "CSI"', 'Critical success index at 1 mm.'),
 ('Column 5, "FB"', 'Frequency bias at 1 mm, where 1.00 is correct.'),
 ('Columns 6 and 7, "FSS-1" and "FSS-5"', 'Fractions Skill Score at a 1-cell and a 5-cell '
  'neighbourhood (about 17 km and 83 km). Higher is better. The 5-cell column is the one the '
  'paper\'s surviving claim rests on.'),
 ('Row - Zero forecast', 'RMSE 5.331, and zeros across every other column because it never forecasts '
  'rain. This row exists to be compared with the two raw WRF rows below it.'),
 ('Rows - IMERG persistence and IMERG advected', 'RMSE 3.204 and 3.087, correlation 0.798 and 0.810, '
  'CSI 0.616 and 0.618, frequency bias 1.00, FSS-5 0.870 and 0.882. These are by far the best scores '
  'in the table - but they require observed rainfall that would not have arrived in time.'),
 ('CNTL inputs - Raw WRF', 'RMSE 10.813, correlation 0.017, CSI 0.164, FB 0.97, FSS-5 0.139. A '
  'correlation of essentially zero means the simulated rain pattern has no relationship with the '
  'observed one, because it is 302 km away. Note that its RMSE is twice the zero forecast\'s.'),
 ('CNTL inputs - Blurred WRF', 'RMSE 5.288, correlation 0.134, CSI 0.228, FB 1.90, FSS-5 0.149. '
  'Blurring halves the error, which is the paper\'s point: no learning was involved. But the '
  'frequency bias of 1.90 shows it now rains over nearly twice the correct area.'),
 ('CNTL inputs - U-Net and Transformer', 'U-Net 6.266 and transformer 5.506, both with correlation '
  'about 0.12 and FSS-5 about 0.21. Both are worse than blurred WRF on RMSE but better on FSS-5.'),
 ('CNTL inputs - Transformer with IMERG history', 'RMSE 3.690, correlation 0.774, CSI 0.570, FSS-5 '
  '0.750. Much better, but not operationally available.'),
 ('DA inputs - Raw WRF', 'RMSE 8.797, correlation 0.232, CSI 0.287, FB 0.86, FSS-5 0.502. Better '
  'than CNTL on every measure, because the storm is only 106 km displaced instead of 302 km.'),
 ('DA inputs - Blurred WRF', 'RMSE 4.674, correlation 0.422, CSI 0.398, FB 1.43, FSS-5 0.501. Again '
  'the lowest error among the WRF-based forecasts, and again at the cost of a 43 per cent excess '
  'rain area.'),
 ('DA inputs - U-Net and Transformer', 'U-Net 5.070 and transformer 4.468, frequency biases 1.04 '
  'and 1.06 - far closer to 1 than blurred WRF - and FSS-5 of 0.575 and 0.563 against the blurred '
  'baseline\'s 0.501.'),
 ('DA inputs - Transformer with IMERG history', 'RMSE 3.097, correlation 0.798, CSI 0.618, FB 1.00, '
  'FSS-5 0.849, essentially matching satellite persistence.'),
 ('What to take from it', 'Read the RMSE column and the frequency-bias column together. The '
  'forecasts with the lowest errors are the ones that spread rain most widely, and that trade-off '
  'is invisible if you read RMSE alone.'),
]

DETAIL['E70'] = [   # Table 8 - bootstrap intervals
 ('Column 1, "Inputs"', 'Whether the network was given CNTL or DA fields.'),
 ('Column 2, "Network"', 'Transformer or U-Net. The last two rows compare the transformer against '
  'the zero forecast instead.'),
 ('Columns 3-6', 'Each gives the 95 per cent paired-bootstrap range of the improvement over blurred '
  'WRF with the same inputs, on four different measures: RMSE, critical success index at 1 mm, the '
  'distance of the frequency bias from 1, and FSS at 5 cells. Positive means the network is better. '
  'Bold means the range lies entirely above zero (significantly better); italic means it lies '
  'entirely below zero (significantly worse); plain means it straddles zero and nothing can be '
  'concluded.'),
 ('Row 1 - CNTL, Transformer', 'RMSE [-0.32, -0.11] in italic, so significantly worse than blurring. '
  'CSI [-0.04, 0.00], no difference. Frequency bias [0.19, 0.55] in bold, significantly better. '
  'FSS-5 [0.04, 0.09] in bold, significantly better.'),
 ('Row 2 - CNTL, U-Net', 'RMSE [-1.32, -0.63], clearly worse. CSI [-0.01, 0.05], no difference. '
  'Frequency bias [0.67, 1.01] and FSS-5 [0.02, 0.10], both significantly better.'),
 ('Row 3 - DA, Transformer', 'RMSE [0.06, 0.35] in bold - the single case where a network beats '
  'blurring on error, and the one Section 3.5 then shows does not replicate across folds. Frequency '
  'bias [0.15, 0.44] and FSS-5 [0.00, 0.12], both favourable, though the FSS lower bound sits right '
  'on zero.'),
 ('Row 4 - DA, U-Net', 'RMSE [-0.68, -0.14], worse. Frequency bias [0.18, 0.50] and FSS-5 [0.04, '
  '0.11], better.'),
 ('Rows 5 and 6 - against the zero forecast', 'With CNTL inputs the transformer gives [-0.41, 0.07], '
  'which includes zero: the network is statistically indistinguishable from forecasting no rain at '
  'all. With DA inputs it gives [0.55, 1.19], comfortably better. This pair of rows is the sharpest '
  'statement of the paper\'s argument.'),
 ('The pattern to notice', 'Every row is favourable on frequency bias and FSS, and unfavourable or '
  'neutral on RMSE. That is not noise - it is the signature of a model that improves the shape and '
  'size of the rain field without moving it to the right place.'),
]

DETAIL['E71'] = [   # Table 9 - settings
 ('Column 1, "Setting"', 'The name of the choice.'),
 ('Column 2, "Value"', 'What it was set to.'),
 ('Row - Input sequence', '4 time levels, which at 3-hourly spacing is 9 hours of history before '
  'the moment being forecast from.'),
 ('Row - Transformer', '2 layers, 4 attention heads, model dimension 64, pre-norm arrangement; '
  '156,806 parameters in total.'),
 ('Row - U-Net', '3 resolution levels, base width 16, group normalisation; 217,458 parameters - '
  'about 39 per cent more than the transformer, so the comparison does not favour the transformer '
  'on size.'),
 ('Row - Optimiser', 'AdamW with a learning rate of 0.0015 and weight decay of 0.0003. AdamW is the '
  'standard choice for transformers; weight decay discourages large weights and so reduces '
  'overfitting.'),
 ('Row - Schedule', 'The learning rate follows a cosine curve down to 0.00001 over 90 epochs, so '
  'training takes large steps early and fine ones at the end.'),
 ('Row - Batch and augmentation', 'Four randomly positioned 48 x 72 crops per training step. '
  'Cropping is the main defence against overfitting, because it gives the network a different view '
  'of the same storm each time.'),
 ('Row - Regularisation', 'Dropout of 0.15 switches off 15 per cent of features at random during '
  'training; gradient clipping at 1.0 caps the size of any single update.'),
 ('Row - Wet threshold', '0.1 mm. Below this a grid point counts as dry, which is what the '
  'occurrence head predicts and what the loss masks on.'),
 ('Row - Checkpoint selection', 'Keep the version with the lowest validation loss, but never before '
  'epoch 15, so that an under-trained network collapsing to persistence cannot be chosen.'),
 ('Row - Ensemble size', 'Experiment A used 3 to 4 networks during cross-validation, 4 for the '
  'held-out window and 12 for one specific 3-hour test. Experiment B used 2 and 4. Averaging '
  'several independently initialised networks removes the luck of a single starting point.'),
 ('Row - Bootstrap', '2000 paired resamples of the test windows, reduced to 1000 for the '
  'performance diagrams where the calculation is repeated at many thresholds.'),
 ('Row - Hardware', 'An NVIDIA T4 GPU, the free tier available on Kaggle.'),
]

# ============================================================== FIGURES
DETAIL['E72'] = [   # Fig 1 - study area
 ('The map', 'Longitude runs along the bottom from 56 to 76 degrees East, latitude up the side from '
  '8 to 24 degrees North. The thin black line is the coastline - India on the right, Arabia and the '
  'Horn of Africa on the left.'),
 ('The shading', 'Total rainfall observed by the IMERG satellite product over the whole study '
  'period, 0000 UTC 24 October to 0000 UTC 31 October 2019, added up window by window.'),
 ('The colour bar', 'Runs from 10 mm in pale blue to over 600 mm in dark red, following the '
  'supervisor\'s standard rainfall colour table. The scale is uneven on purpose - the steps are '
  'close together at low values and wide apart at high ones - so that both light and heavy rain '
  'are visible on the same map.'),
 ('The red line', 'The IBTrACS best track: where the storm centre actually was, according to the '
  'official post-event analysis. It is drawn only for 24 to 31 October, the same period as the '
  'shading, so that the two describe the same stretch of time.'),
 ('The open circles and date labels', 'One circle per day at 0000 UTC, labelled 24 Oct through 31 '
  'Oct. Reading along them shows the storm moving east-north-east at first, then turning back '
  'towards the west-north-west after 26 October.'),
 ('The dashed box', 'The analysis domain - the region of WRF output used in this study, 58.1 to '
  '73.8 degrees East and 12.0 to 22.0 degrees North. Everything in the rest of the paper happens '
  'inside this box.'),
 ('What to look at', 'The heaviest rain lies in a band running north-east from the centre of the '
  'sea towards the Indian coast, and the track passes along the northern edge of it. This is the '
  'rainfall that the rest of the paper tries to predict.'),
]

DETAIL['E73'] = [   # Fig 2 - architecture
 ('Reading direction', 'Data flows left to right. Each box is one stage; the arrows show what '
  'feeds into what.'),
 ('Box: Atmospheric state', 'The input on the top left. Five variables - u and v wind components, '
  'perturbation potential temperature, temperature and relative humidity - at ten pressure levels '
  'and four consecutive times, plus a mask marking which points hold valid data.'),
 ('Box: Rainfall history', 'The input on the bottom left: the rainfall at the same four times, plus '
  'the difference between consecutive frames, which gives the network a crude sense of which way '
  'the rain is moving.'),
 ('Box: 3-D convolution', 'Squashes the ten vertical levels into 24 flat feature maps, so the rest '
  'of the network works in two dimensions.'),
 ('Box: 2-D convolution', 'Encodes the rainfall and its change into 12 feature maps.'),
 ('Box: Encoder', 'Joins the two streams into 36 channels and halves the resolution twice using '
  'strided convolutions, so the grid becomes a quarter of its original size. Working at lower '
  'resolution keeps the number of parameters small.'),
 ('Box: Transformer (highlighted in blue)', 'The heart of the design. At each remaining grid cell '
  'it treats the four times as a short sequence and lets them attend to one another - two layers, '
  'four attention heads. The important detail is that attention runs over time only, not over '
  'space; attending over space would need far more parameters than 52 training examples can '
  'support.'),
 ('Box: Decoder', 'Upsamples back to the original resolution, using skip connections that carry '
  'fine detail forward from the encoder so it is not lost.'),
 ('Box: Occurrence', 'The first output: the probability that rain exceeds 0.1 mm at each point.'),
 ('Box: Intensity', 'The second output: not the rainfall itself, but a correction added to the most '
  'recent rainfall frame. That is what "last frame + delta" means.'),
]

DETAIL['E74'] = [   # Fig 3 - lead time
 ('Layout', 'Four panels in two rows. The left column (a, c) uses CNTL inputs, the right column '
  '(b, d) uses DA inputs.'),
 ('Panels (a) and (b) - the axes', 'Lead time along the bottom, from 3 to 12 hours; error (RMSE) in '
  'millimetres per 3 hours up the side. Lower is better, and every line rises because forecasting '
  'further ahead is harder.'),
 ('Panels (a) and (b) - the three lines', 'One line for Eulerian persistence, one for advected '
  'persistence, and one for the network. The gap between the network line and the other two widens '
  'as the lead increases.'),
 ('Panels (c) and (d) - the axes', 'Lead time along the bottom again; up the side, how much better '
  'the network is than advected persistence, in millimetres per 3 hours. Zero means no difference.'),
 ('Panels (c) and (d) - the markers and whiskers', 'Each marker is the best estimate of the '
  'improvement and the whisker is its 95 per cent bootstrap range. A filled marker means the range '
  'excludes zero, so the improvement is significant; an open marker means it does not.'),
 ('What to look at', 'Two things. In the upper panels, the network line rising more slowly than the '
  'persistence lines - that is the evidence it is using the simulated atmosphere. In the lower '
  'panels, the markers only becoming filled at the longer leads - that is the honest limit on what '
  'can be claimed.'),
]

DETAIL['E75'] = [   # Fig 4 - track
 ('Panel (a) - the map', 'Longitude along the bottom, latitude up the side, with the coastline '
  'drawn in. Three tracks are plotted over the same period, 0000 UTC 24 October to 0000 UTC 31 '
  'October 2019.'),
 ('Panel (a) - the colours', 'Red is the observed IBTrACS track. Black is the CNTL simulation. '
  'Green is the DA simulation. These follow the supervisor\'s standard convention and are used the '
  'same way throughout the paper.'),
 ('Panel (a) - the open markers', 'Placed at 0000 UTC each day, so the three tracks can be compared '
  'at the same moments rather than just as shapes.'),
 ('Panel (b) - the axes', 'Simulation hour along the bottom, from 0 to 168; track error in '
  'kilometres up the side. The error is the great-circle distance between the simulated storm '
  'centre and the observed one at that moment.'),
 ('Panel (b) - the shading', 'Marks the held-out window, hours 96 to 168, which is 28 to 31 '
  'October. This is the period all the forecast scores are computed over.'),
 ('What to look at', 'In panel (a), the black CNTL track peeling away to the west and south of the '
  'red observed track while the green DA track stays close to it. In panel (b), the black line '
  'climbing steadily to 263 km by day seven while the green line stays between 49 and 111 km '
  'throughout. The averages are 148 km and 85 km.'),
]

DETAIL['E76'] = [   # Fig 5 - displacement
 ('Layout', 'Four panels. Panel (a) runs across the top; panels (b), (c) and (d) sit side by side '
  'below it. Panels (b), (c) and (d) all describe the same period: 0000 UTC 28 October to 0000 UTC '
  '31 October 2019, the held-out window, which is stamped on each of them.'),
 ('Panel (a) - the axes', 'Along the bottom, the simulation hour from 0 to 168 with the '
  'corresponding date underneath each tick, so hour 0 is 24 October and hour 168 is 31 October. Up '
  'the side, the spatial correlation between the simulated and observed rainfall for each 3-hour '
  'window, from -0.35 to 1.0.'),
 ('Panel (a) - the lines', 'Black with square markers is CNTL, green with triangles is DA. The '
  'horizontal line at zero marks no relationship at all.'),
 ('Panel (a) - the vertical dividers and labels', 'Split the run into early, middle and late thirds, '
  'with the mean correlation for each printed above: CNTL +0.54, +0.34 and 0.00; DA +0.57, +0.45 '
  'and +0.21.'),
 ('Panel (a) - the grey shading', 'Marks the held-out window, hours 96 to 168. Everything in panels '
  '(b) to (d) is computed inside this shaded region.'),
 ('Panel (b) - IMERG observed rainfall', 'What actually fell over the held-out window, in '
  'millimetres, on the same map projection and colour table used in Figure 1. This panel is here so '
  'the two shift maps beside it can be read against the rain they were computed from.'),
 ('Panels (c) and (d) - the axes', 'These are not maps of the sea. The horizontal axis is how far '
  'east the simulated rainfall has been slid, in kilometres, and the vertical axis how far north. '
  'The centre of each panel, where both are zero, is the simulation left where the model put it.'),
 ('Panels (c) and (d) - the colours', 'Each point shows the mean spatial correlation with the '
  'observations that would result from that particular shift, from 0 in white through to above 0.55 '
  'in dark red.'),
 ('Panels (c) and (d) - the cross and the circle', 'The black cross marks zero shift, the '
  'simulation as it stands. The white circle marks the shift that produces the best match. The '
  'distance between them is the displacement error.'),
 ('Panels (c) and (d) - the labels', 'The box in the top-left corner gives the correlation with no '
  'shift at all: 0.02 for CNTL, 0.23 for DA. The bold text beside the circle gives the best '
  'correlation and how far the field had to move to reach it: 0.49 at 302 km for CNTL, 0.57 at 106 '
  'km for DA.'),
 ('What to look at', 'In panel (a), the black line falling to zero while the green stays above it. '
  'In panels (c) and (d), how far the white circle sits from the black cross - a long way for CNTL, '
  'much less for DA - and that both peaks are sharp and well inside the edge of the searched area, '
  'which is what makes the 302 km and 106 km figures reliable rather than lower bounds.'),
]

DETAIL['E77'] = [   # Fig 6 - maps
 ('The window', 'Every panel shows the same three hours: 0000 to 0300 UTC on 28 October 2019, the '
  'first window of the held-out period.'),
 ('Panel 1 - IMERG observed', 'What actually fell, from the satellite. This is the target every '
  'other panel is trying to match.'),
 ('Panel 2 - WRF CNTL', 'The raw control simulation. A realistic-looking storm, in the wrong place.'),
 ('Panel 3 - WRF DA', 'The raw data-assimilation simulation, noticeably closer to the observations.'),
 ('Panel 4 - Blurred WRF DA', 'The same field smoothed with a Gaussian filter and rescaled. This is '
  'the baseline the networks have to beat, and the panel shows why beating it is harder than it '
  'sounds - and also why beating it on error alone would not mean much.'),
 ('Panel 5 - IMERG advected', 'The observed rainfall from three hours earlier, slid along its '
  'motion. A forecast that uses no simulation at all.'),
 ('Panel 6 - the network', 'The transformer\'s output for the same window.'),
 ('The panel headings', 'Each gives that panel\'s Fractions Skill Score at a 5-cell neighbourhood '
  'and its maximum rainfall accumulation, so the numbers can be read directly against the picture.'),
 ('The colour table', 'The same rainfall scale as Figure 1, in millimetres per 3 hours, so all '
  'panels and all figures are directly comparable.'),
 ('What to look at', 'Compare the blurred panel with the network panel. The blurred field has a '
  'respectable error score but spreads light rain across a wide area and flattens the heavy core to '
  'a maximum of about 20 mm. The network keeps a tight, intense core. That visual difference is '
  'exactly what the frequency-bias and FSS columns in Tables 7 and 8 are measuring.'),
]

DETAIL['E78'] = [   # Fig 7 - late window
 ('The window', 'The same six panels as Figure 6, but for 2100 UTC on 30 October to 0000 UTC on 31 '
  'October 2019 - the very last window of the held-out period.'),
 ('What has gone wrong - CNTL', 'The simulated storm has drifted so far west that it now sits on '
  'the edge of the domain, partly outside the area being verified.'),
 ('What has gone wrong - DA', 'A second rotating system appears in the south-east corner. This is '
  'not a model error: it matches the position of Maha, the second cyclone that genuinely formed '
  'over the Arabian Sea on 30 October 2019 and is mentioned in Section 2.1.'),
 ('What has gone wrong - the network', 'Faced with two circulations where its training examples had '
  'one, it hedges and spreads light rain between them.'),
 ('Why it is in the paper', 'Showing the method failing, with a physical explanation for why, is '
  'more convincing than showing only the window where it worked. It also marks the boundary of what '
  'a single-storm model can be expected to handle.'),
]

DETAIL['E79'] = [   # Fig 8 - performance diagrams
 ('What a performance diagram is', 'An unusual but very efficient plot: four scores on one pair of '
  'axes. Each forecast is a single point, and where that point falls tells you all four.'),
 ('The axes', 'Success ratio along the bottom - of the places the forecast said it would rain, what '
  'fraction really did. Probability of detection up the side - of the places it really rained, what '
  'fraction the forecast caught. Both run from 0 to 1, and the perfect forecast sits in the '
  'top-right corner.'),
 ('The curved contours', 'Lines of constant critical success index. Moving outward, towards the '
  'top-right, means a better combined score.'),
 ('The dashed straight lines through the origin', 'Lines of constant frequency bias. The diagonal '
  'is a bias of exactly 1. Above it the forecast rains over too much area, below it too little.'),
 ('The whiskers', '95 per cent bootstrap ranges on both detection and success ratio, so the reader '
  'can see which separations are real.'),
 ('Open against filled markers', 'Open markers use CNTL inputs, filled markers use DA inputs. The '
  'filled ones sit consistently closer to the top-right, which is the benefit of assimilation shown '
  'in yet another way.'),
 ('Panel (a) at 1 mm and panel (b) at 5 mm', 'The 1 mm panel is about light rain and rain area; the '
  '5 mm panel is about heavy rain. The networks\' advantage is clearest in panel (b), where the '
  'transformer reaches a success ratio of 0.61 against blurred WRF\'s 0.37 while giving up only a '
  'little detection, 0.44 against 0.48.'),
]

DETAIL['E80'] = [   # Fig 9 - FSS
 ('Layout', 'Four panels. The top row uses the 1 mm threshold, the bottom row 5 mm. The left column '
  'uses CNTL inputs, the right column DA inputs.'),
 ('The axes', 'Neighbourhood width along the bottom, in kilometres, growing from a single grid cell '
  'to several hundred kilometres. Fractions Skill Score up the side, from 0 to 1.'),
 ('Why the lines rise', 'Every forecast improves as the neighbourhood widens, because a bigger box '
  'forgives a bigger positional error. The question is not whether a forecast reaches useful skill '
  'but at what width it does.'),
 ('The grey horizontal line', 'The useful-skill threshold - 0.56 at 1 mm and 0.52 at 5 mm. It is '
  'not a round number chosen for convenience: it is 0.5 plus half the observed base rate, which is '
  'the score a forecast would reach by chance given how often it actually rained.'),
 ('How to read a result off it', 'Find where a line crosses the grey threshold, then read the '
  'neighbourhood width underneath. That width is the scale at which the forecast becomes '
  'trustworthy.'),
 ('What to look at', 'In the bottom-right panel, 5 mm with DA inputs, the network lines cross the '
  'threshold at about 50 km while raw and blurred WRF need about 150 km. In the bottom-left panel, '
  'with CNTL inputs, nothing based on the simulation crosses until about 400 km - the 302 km '
  'displacement is simply too large to recover from.'),
]

DETAIL['E81'] = [   # Fig 10 - scaling
 ('The axes', 'Number of training examples available in the fold along the bottom - 18, 26, 33 and '
  '40 - and cross-validated RMSE in millimetres per 3 hours up the side. Lower is better.'),
 ('Panel (a) and panel (b)', 'CNTL inputs on the left, DA inputs on the right.'),
 ('The lines', 'One for the transformer, one for the U-Net, and one for the blurred-WRF baseline, '
  'which is refitted separately on each fold so the comparison stays fair.'),
 ('The triangles', 'Where a value would fall off the top of the axis it is drawn as a triangle at '
  'the edge and labelled with its real number, rather than being silently clipped. These mark the '
  'folds where a network performed very badly, mostly the U-Net on the smallest fold.'),
 ('What to look at', 'Two things. First, at 18 examples both networks are worse than the raw '
  'simulation they are meant to be improving - there is simply not enough data. Second, and more '
  'important, the network lines are still falling at 40 examples, the largest training set '
  'available. A curve that has flattened would mean the model has learned all it can; a curve still '
  'falling means more data would still help. That is the entire basis for the paper\'s closing '
  'recommendation.'),
]

# ============================================================== EQUATIONS
DETAIL['E17'] = [   # Eq 1 - rainfall increment
 ('y with subscript i', 'The rain that fell during window number i. This is the quantity the '
  'network is trained to predict and the quantity that is verified.'),
 ('R with subscript i', 'The running total of rainfall the model has produced from the start of '
  'the simulation up to time i. It never decreases.'),
 ('R(i+1) minus R(i)', 'The difference between two consecutive running totals, which is the rain '
  'that fell in between them - a 3-hour window in this study.'),
 ('max( ... , 0)', 'Take whichever is larger, the difference or zero. Interpolating model output '
  'onto a regular grid can occasionally make a later total very slightly smaller than an earlier '
  'one, which would give a physically impossible negative rainfall; this clips those to zero.'),
 ('Worked example', 'If the total was 40.0 mm at 0000 UTC and 52.5 mm at 0300 UTC, then 12.5 mm '
  'fell in that window.'),
]

DETAIL['E20'] = [   # Eq 2 - IMERG accumulation
 ('A with subscript k', 'The observed rainfall total, in millimetres, for the 3-hour window ending '
  'at WRF time k.'),
 ('r with subscript j', 'One IMERG half-hourly value: a rain rate in millimetres per hour.'),
 ('The summation from j = 1 to 6', 'Add up the six half-hourly values that fall inside the 3-hour '
  'window. Six half-hours make three hours.'),
 ('The factor 0.5', 'Converts a rate into an amount. A rate of 4 mm per hour sustained for half an '
  'hour deposits 2 mm, so each value is multiplied by 0.5 hours.'),
 ('Which three hours', 'The window ENDING at the WRF timestamp, matching Equation (1) where window '
  'i runs from time i to time i+1. The paper states that every window received exactly six '
  'granules, with none missing.'),
 ('Worked example', 'Six consecutive rates of 2, 3, 5, 4, 2 and 0 mm per hour give (2+3+5+4+2+0) x '
  '0.5 = 8 mm for that 3-hour window.'),
]

DETAIL['E23'] = [   # Eq 3 - anchor
 ('i-hat with subscript t+1', 'The intensity the network predicts for the next window.'),
 ('r with subscript t', 'The rainfall field at the most recent input time - the "last frame".'),
 ('f-int(z)', 'The correction the intensity head computes from z, the features produced by the '
  'decoder. It can be positive or negative.'),
 ('Why it is written this way', 'The network is not asked to produce a rainfall field from nothing. '
  'It starts from "the next three hours look like the last three" - which is already a reasonable '
  'forecast - and only has to learn the difference. With 52 training examples, learning a small '
  'correction is far more achievable than learning the whole field.'),
 ('The catch', 'If the correction stays near zero the network simply reproduces persistence and '
  'scores quite well without having learned anything. That is why Section 2.4 refuses to select a '
  'checkpoint before epoch 15.'),
]

DETAIL['E24'] = [   # Eq 4 - loss
 ('The script L on the left', 'The loss: a single number measuring how wrong the network currently '
  'is. Training adjusts the parameters to make it as small as possible.'),
 ('BCE(o, w)', 'Binary cross-entropy between the occurrence output o and the truth w. It is the '
  'standard penalty for a yes-or-no prediction, and it punishes confident mistakes far more than '
  'hesitant ones.'),
 ('w', 'The wet mask: 1 where the observed rainfall exceeds 0.1 mm, 0 where it does not.'),
 ('The fraction', 'The intensity penalty. The top adds up the squared error at every point, each '
  'multiplied by w; the bottom divides by the number of wet points. Because w is zero at dry '
  'points, dry points contribute nothing.'),
 ('Why mask the dry points', 'Rain is zero at most places most of the time. Without the mask the '
  'network could drive the loss down simply by predicting almost nothing everywhere, which is the '
  'opposite of useful.'),
 ('y-tilde = log(1 + y) / s', 'The compressed target. Taking a logarithm stops a handful of 200 mm '
  'cells from dominating the gradient and drowning out everything else. Adding 1 before the '
  'logarithm keeps it defined at zero rainfall.'),
 ('s', 'A scale factor that puts the compressed values in a convenient numerical range. It is '
  'measured from the training targets only - never from validation or test data - which is one of '
  'the leakage controls described in Section 2.5.'),
]

DETAIL['E25'] = [   # Eq 5 - inference
 ('y-hat on the left', 'The final forecast in millimetres, as reported in every table.'),
 ('g', 'The gain: a single multiplier applied to the whole field, chosen on the validation window '
  'so that the forecast rains over about the right area at the 1, 5 and 10 mm thresholds together.'),
 ('The indicator function with sigma(o) >= tau', 'A switch. Sigma turns the occurrence output into '
  'a probability between 0 and 1; if that probability reaches the threshold tau the switch is 1 and '
  'rain is allowed, otherwise it is 0 and the point is set dry.'),
 ('tau', 'That threshold, chosen on the validation window to bring the 1 mm frequency bias as close '
  'to 1 as possible. A lower tau means rain is forecast over a larger area.'),
 ('exp(s x max(i-hat, 0)) - 1', 'Undoes the compression from Equation (4). The max with zero '
  'discards negative predictions, multiplying by s reverses the scaling, the exponential reverses '
  'the logarithm, and subtracting 1 reverses the "1 +" that was added.'),
 ('Why calibration is needed at all', 'A network trained on squared error hedges: predicting a '
  'little rain in a lot of places is safer than committing. Left uncalibrated it under-forecasts '
  'both the area and the intensity of rain. Tau and g correct that - and both are fitted on '
  'validation data and refitted inside every cross-validation fold.'),
]

DETAIL['E33'] = [   # Eq 6 - RMSE
 ('N', 'The number of grid points being scored.'),
 ('y-hat with subscript n', 'The forecast rainfall at grid point n.'),
 ('y with subscript n', 'The observed rainfall at the same point.'),
 ('The difference, squared', 'Squaring removes the sign, so over-forecasting and under-forecasting '
  'both count as errors, and it makes large errors count disproportionately: being wrong by 20 mm '
  'is four times as costly as being wrong by 10 mm.'),
 ('The sum and the 1/N', 'Add the squared errors over every point and divide by how many there '
  'were - the mean squared error.'),
 ('The square root', 'Returns the answer to the units of rainfall, millimetres per 3 hours, so it '
  'can be read directly.'),
 ('Why this matters to the paper', 'The squaring is what creates the double penalty. A storm in the '
  'wrong place produces two large errors - a miss and a false alarm - and squaring makes that pair '
  'far more expensive than the single error of forecasting no rain at all. That is why a zero '
  'forecast can beat a physically realistic simulation.'),
]

DETAIL['E34'] = [   # Eq 7 - CC
 ('The numerator', 'For each point, how far the forecast is from its own average, multiplied by '
  'how far the observation is from its average, summed over all points. It is large and positive '
  'when the two fields are high and low in the same places.'),
 ('The bars over y-hat and y', 'The spatial averages of the forecast and observed fields.'),
 ('The denominator', 'A normalising factor built from how much each field varies on its own, which '
  'forces the result into the range -1 to +1.'),
 ('What the value means', '+1 is a perfect match of pattern, 0 means no relationship at all, and '
  'negative means the forecast is high where the observation is low.'),
 ('The key property', 'Correlation ignores amplitude completely. A forecast with exactly the right '
  'pattern but half the rainfall still scores 1.0. That is what makes it the right tool for the '
  'displacement analysis in Section 3.2, where the question is whether the rain has the right shape '
  'in the wrong place.'),
]

DETAIL['E36'] = [   # Eq 8 - categorical
 ('Setting it up', 'Choose a rainfall threshold, say 1 mm. Every grid point then falls into one of '
  'four categories, counted over all test windows together.'),
 ('h - hits', 'The forecast said rain above the threshold and the observation agreed.'),
 ('m - misses', 'The observation had rain above the threshold but the forecast did not.'),
 ('f - false alarms', 'The forecast had rain above the threshold but the observation did not.'),
 ('POD = h / (h + m)', 'Probability of detection. Of everything that really happened, what fraction '
  'did the forecast catch? 1 is perfect. A forecast of rain everywhere scores 1 here, which is why '
  'it is never read alone.'),
 ('SR = h / (h + f)', 'Success ratio. Of everything the forecast predicted, what fraction was real? '
  '1 is perfect. A forecast that predicts rain in one certain place scores 1 here, which is the '
  'opposite failure.'),
 ('CSI = h / (h + m + f)', 'Critical success index, which combines both by counting hits against '
  'everything that went wrong either way. It cannot be fooled by either extreme.'),
 ('FB = (h + f) / (h + m)', 'Frequency bias: the number of points the forecast rained on divided by '
  'the number that really rained. Exactly 1 is correct. Above 1 the forecast rains over too much '
  'area, below 1 too little. Note that it says nothing about whether the rain is in the right '
  'place - a forecast can have a perfect frequency bias and be completely wrong.'),
]

DETAIL['E38'] = [   # Eq 9 - FSS
 ('The idea first', 'Instead of asking "did it rain at this exact point", lay a box of n by n grid '
  'cells over each point and ask "what fraction of this box was raining". Do that for the forecast '
  'and for the observation, then compare the two fractions.'),
 ('P', 'The forecast fraction: of the cells in the neighbourhood, the proportion exceeding the '
  'threshold.'),
 ('O', 'The same fraction computed from the observations.'),
 ('The angle brackets', 'An average taken over every point and every test window.'),
 ('The numerator, mean of (P - O) squared', 'How different the two fraction fields are. Zero if '
  'they agree everywhere.'),
 ('The denominator, mean of P squared plus mean of O squared', 'A normalising term that scales the '
  'result by how much rain there was to get right in the first place.'),
 ('1 minus the ratio', 'Turns an error into a skill score. FSS = 1 is perfect; FSS = 0 means the '
  'forecast and observation have no overlap at that neighbourhood size.'),
 ('Why the neighbourhood size is swept', 'A single FSS value is of limited use. Computing it across '
  'a range of widths, as Figure 9 does, answers the practically useful question: how large an area '
  'do I have to average over before this forecast becomes trustworthy? For this study the answer is '
  'about 50 km with DA inputs and about 150 km for raw or smoothed WRF.'),
 ('The useful-skill threshold', 'A forecast counts as useful above 0.5 plus half the observed base '
  'rate - the fraction of points that were raining. This is the score a random forecast with the '
  'right rain area would achieve, so beating it means doing better than chance.'),
]
