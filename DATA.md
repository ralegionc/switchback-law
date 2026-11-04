# Data

All tracks come from the [Movebank Data Repository](https://datarepository.movebank.org), downloaded through its public API by `src/download_tracks.py`. Raw CSVs are reduced to time, position and animal ID (`data/derived/tracks/*.parquet`) and then deleted. The track files are not in this repository; rerun the download to rebuild them.

Round 2 adds hikes from [hikr.org](https://www.hikr.org), as collected on Kaggle ([`roccoli/gpx-hike-tracks`](https://www.kaggle.com/datasets/roccoli/gpx-hike-tracks), about 12,000 GPX files scraped in spring 2018, CC0). The publisher simplified the tracks with gpxpy before release, which removes points along near-straight stretches. User names are replaced by anonymous IDs in every output here. Round 2 terrain inside the United States is [USGS 3DEP 1/3 arc-second](https://www.usgs.gov/3d-elevation-program) (about 10 m), public domain.

Terrain is the [Copernicus GLO-30 DEM](https://registry.opendata.aws/copernicus-dem/), read tile by tile from the public AWS bucket into memory; nothing is cached. Body masses are from [PanTHERIA](https://esapubs.org/archive/ecol/E090/184/) (Jones et al. 2009), adult mean, except livestock guardian dogs (breed standard, 40 kg).

Studies on flat ground or with daily fixes were dropped before download (see `SKIP` in `src/download_tracks.py`). Of those downloaded, every animal with a median fix interval over 30 minutes is dropped at analysis, which removes the Galápagos tortoises and most ungulate and large-carnivore animals. The 2008 Ya Ha Tinda elk file is excluded as it repeats the 2001-2020 population.

| Study | Authors | Year | Reference | Licence |
|---|---|---|---|---|
| Leopards, vervets, and baboons in Laikipia, Kenya [baboons] | Isbell, Lynne A.; Bidner, Laura R. | 2024 | https://doi.org/10.1098/rspb.2024.1330 | Attribution 4.0 International |
| Reindeer movement in East Iceland | Ágústsdóttir, Kristín; Þórisson, Skarphéðinn G. | 2022 | https://doi.org/10.5441/001/1.vp4cf4qg/3 | CC0 1.0 Universal |
| Ya Ha Tinda elk project, Banff National Park, 2001-2020 (females) | Hebblewhite, Mark; Merrill, Evelyn; Martin, Hans | 2020 | https://doi.org/10.1111/1365-2656.12495 | CC0 1.0 Universal |
| GPS tracking of bobcats and coyotes in northern Washington | Prugh, Laura R. | 2023 | https://doi.org/10.1126/science.adf2472 | CC0 1.0 Universal |
| Bobcat habitat connectivity study in central California | Serieys, Laurel E.K.; Matsushima, Stephani S.; Wilmers, Christopher C. | 2024 | https://doi.org/10.1016/j.biocon.2020.108930 | CC0 1.0 Universal |
| Allometric and temporal scaling of movement characteristics in Galapagos tortoises | Bastille-Rousseau, Guillaume; Yackulic, Charles B.; Frair, Jacqueline L. | 2016 | https://doi.org/10.1111/1365-2656.12561 | CC0 1.0 Universal |
| Hebblewhite Alberta-BC Wolves | Hebblewhite, Mark | 2025 | https://doi.org/10.1007/s00442-007-0661-y | Attribution 4.0 International |
| A multi-scale test of the forage maturation hypothesis in a partially migratory ungulate population | Hebblewhite, Mark; Merrill, Evelyn | 2016 | https://doi.org/10.1890/06-1708.1 | CC0 1.0 Universal |
| Carnivore movements near Black Rock Forest New York [part] | LaPoint, Scott | 2026 | https://doi.org/10.1126/science.adq3396 | Attribution 4.0 International |
| Wyoming Bighorn Mountain Moose [part] | Martinez, Lindsay A.; Thomas, Tim; Stewart, Cheyenne | 2026 | https://doi.org/10.1126/science.adq3396 | CC0 1.0 Universal |
| Olympic Cougar Project | Elbroch, L. Mark; Sager-Fradkin, Kim | 2026 | https://doi.org/10.1002/eap.70101 | Attribution-NonCommercial 4.0 International |
| Snowy Range Moose in Wyoming (2019-2020) | Verzuh, Tana L.; Monteith, Kevin L.; Class, Corey | 2026 | https://doi.org/10.1126/science.adq3396 | Attribution-NonCommercial 4.0 International |
| GPS tracking of cougars in Utah by UDWR (2019-2020) | DeBloois, Darren; Young, Julie K.; Avgar, Tal | 2026 | https://doi.org/10.1126/science.adq3396 | CC0 1.0 Universal |
| Wolves, Stahler, Yellowstone National Park [part] | Stahler, Daniel R. | 2026 | https://doi.org/10.1126/science.adq3396 | CC0 1.0 Universal |
| So close yet so far: movement patterns of livestock guarding dogs in a shared landscape in Romania | Smith, Bethany R.; Yarnell, Richard W.; Whitehouse-Tedd, Katherine | 2026 | https://doi.org/10.1002/2688-8319.70245 | Attribution-NonCommercial 4.0 International |
| GPS tracking of ungulates in Utah by UDWR (2019-2020) | Avgar, Tal; DeBloois, Darren; Mangus, Dax | 2026 | https://doi.org/10.1126/science.adq3396 | CC0 1.0 Universal |
| Bighorn sheep and mule deer in Wyoming (2019-2020) | Monteith, Kevin L.; Wagler, Brittany; Smiley, Rachel | 2026 | https://doi.org/10.1126/science.adq3396 | Attribution-NonCommercial 4.0 International |
| Wyoming Sublette Mule Deer (2018-2020) | Wilde, Luke; Monteith, Kevin L.; Kauffman, Matthew J. | 2026 | https://doi.org/10.1126/science.adq3396 | CC0 1.0 Universal |
| Jackson Moose [part] | Courtemanch, Alyson B. | 2026 | https://doi.org/10.1002/ecs2.70129 | Attribution-NonCommercial 4.0 International |
| The small home ranges and large local ecological impacts of pet cats [New Zealand] | Kikillus, Heidy; Woods, Lisa | 2020 | https://doi.org/10.1111/acv.12563 | CC0 1.0 Universal |
| Science update for the South Peace Northern Caribou (Rangifer tarandus caribou pop. 15) in British Columbia | Seip, Dale R.; Price, Elena | 2019 | https://doi.org/10.5441/001/1.p5bn656k | CC0 1.0 Universal |
| Where do livestock guardian dogs go? Movement patterns of free-ranging Maremma sheepdogs | van Bommel, Linda; Johnson, Chris N. | 2014 | https://doi.org/10.1371/journal.pone.0111444 | CC0 1.0 Universal |
| Bobcat spatial ecology study in the Olympic Peninsula, Washington | Serieys, Laurel E.K.; Wong, Wai-Ming | 2025 | http://doi.org/10.1016/j.foreco.2025.122764 | CC0 1.0 Universal |
| Feral horse (Equus ferus caballus), Wyoming/Colorado, USA | Scasta, John D.; Hennig, Jacob D.; Beck, Jeffrey L. | 2022 | https://doi.org/10.1002/jwmg.22329 | CC0 1.0 Universal |
| A pilot study on the home range and movement patterns of the Andean Fox Lycalopex culpaeus (Molina, 1782) in Cotopaxi National Park, Ecuador | Castellanos, Armando | 2021 | https://doi.org/10.1515/mammalia-2020-0195 | CC0 1.0 Universal |
| Human selection of elk behavioural traits in a landscape of fear | Boyce, Mark S.; Ciuti, Simone | 2020 | https://doi.org/10.1098/rspb.2012.1483 | Attribution 4.0 International |
| Home range use and movement patterns of non-native feral goats in a tropical island montane dry landscape | Chynoweth, Mark W | 2015 | https://doi.org/10.1371/journal.pone.0119231 | CC0 1.0 Universal |
| Using conservation technologies to understand the life of Andean Bears in and near Manu National Park [part] | Pillco Huarcaya, Ruthmery; Whitworth, Andrew; Thomas, Mark | 2024 | https://doi.org/10.1002/ece3.70304 | Attribution-NonCommercial 4.0 International |

Licences differ: several studies are CC BY-NC 4.0, so the derived results here are for non-commercial use with attribution to the study authors above.
