"""Generate independent IW4x raw multiplayer weapon profiles.

Only the names of assets mounted by IW4x are referenced. No source weapon,
model, animation or material file is read by this builder. Motion and reload
timings below are in milliseconds. The raw format expects seconds.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
import re

import arsenal_reload
from arsenal_finishes import SLOTS as CAMO


@dataclass(frozen=True)
class Profile:
    platform: str
    label: str
    view: str
    world: str
    animation: str
    sound: str
    icon: str
    magazine: int
    interval: int
    near: int
    far: int
    range_start: int
    range_end: int
    ads: int
    reload: int
    empty: int
    kick: float
    speed: float
    single: bool = False
    loader: str = ""
    suppressed: str = ""
    aspect: int = 4
    extended: int = 0
    burst: int = 0

    @property
    def cycle_ms(self):
        if self.platform == "spas12":
            return {"bw_stakeout": 556, "bw_r870": 715, "bw_ksg": 647, "bw_ksg12": 628}.get(self.view, 672)
        if self.platform == "cheytac":
            return 887 if self.animation == "m40a3" else 933
        return 0

    def capacity(self, extended):
        if extended:
            return self.extended or self.magazine * 3 // 2
        return self.magazine

    @property
    def authored(self):
        return self.view.startswith("bw_")


# Different roles with a similar time to kill to the local roster. Stock
# classes retain every original stat and keep their original weapon IDs.
PROFILES = {
    "famasauto": Profile("famas", "FAMAS Auto", "bw_famasauto", "bw_famasauto", "famas", "famas", "bw_famasauto",
                         30, 68, 32, 21, 850, 1820, 235, 2180, 2760, 1.0, 0.95),
    "augrifle": Profile("aug", "AUG", "bw_augrifle", "bw_augrifle", "aug", "aug", "bw_augrifle",
                        30, 76, 35, 23, 860, 1780, 248, 2390, 2940, 1.08, 0.95),
    "falauto": Profile("fal", "FAL OSW", "bw_falauto", "bw_falauto", "fal", "fnfal", "bw_falauto",
                       25, 107, 42, 29, 1000, 2050, 270, 2340, 3020, 1.42, 0.94, extended=34),
    "scar30": Profile("scar", "SCAR-H 30", "bw_scar30", "bw_scar30", "scar_h", "scar", "bw_scar30",
                      30, 102, 39, 26, 1070, 2100, 264, 2280, 2860, 1.2, 0.94),
    "vectorfast": Profile("kriss", "Vector K10", "bw_vectorfast", "bw_vectorfast", "kriss", "kriss", "bw_vectorfast",
                          36, 64, 27, 16, 510, 1320, 183, 1990, 2430, 0.88, 1.0),
    "acr68": Profile("masada", "ACR 6.8", "bw_acr68", "bw_acr68",
                     "masadahb_open", "magpul", "bw_acr68", 30, 88, 36, 23, 970, 2020, 249, 2030, 2570, 0.86, 0.95),
    "m14ebr": Profile("m21", "MK14", "bw_m14ebr", "bw_m14ebr", "m14ebr", "m14sniper", "bw_m14ebr",
                      20, 132, 53, 38, 1180, 2550, 310, 2490, 3120, 1.72, 0.92, single=True),
    "mp5compact": Profile("mp5k", "MP5", "bw_mp5compact", "bw_mp5compact", "mp5_grip", "mp5", "bw_mp5compact",
                          30, 75, 35, 18, 535, 1170, 187, 2170, 2780, 0.96, 1.0),
    "m4commando": Profile("m4", "Commando", "bw_m4commando", "bw_m4commando", "m4", "m4carbine", "bw_m4commando",
                          30, 80, 35, 22, 820, 1750, 224, 2060, 2470, 1.14, 0.96),
    "scar556": Profile("scar", "SCAR-L", "bw_scar556", "bw_scar556", "scar_h", "scar", "bw_scar556",
                       30, 82, 34, 24, 990, 2100, 239, 2270, 2810, 0.98, 0.95),
    "tavorcqb": Profile("tavor", "MTAR", "bw_tavorcqb", "bw_tavorcqb", "tavor_hb_open", "tavor", "bw_tavorcqb",
                        30, 79, 35, 22, 790, 1640, 219, 2360, 3030, 1.07, 0.97),
    "mp932": Profile("tmp", "MP9", "bw_mp932", "bw_mp932", "tmp", "pp2000", "bw_mp932",
                     32, 68, 27, 16, 395, 965, 169, 1820, 2210, 1.24, 1.0, aspect=2),
    "service": Profile("usp", "M1911 .45", "bw_service", "bw_service", "usp", "m1911colt45", "bw_service",
                       7, 126, 48, 24, 490, 1140, 155, 1580, 1950, 1.24, 1.0, single=True, loader="m1911colt", aspect=2),
    "m14classic": Profile("fal", "M14", "bw_m14classic", "bw_m14classic", "fal", "m14sniper", "bw_m14classic",
                          20, 138, 50, 40, 1500, 2000, 250, 2500, 3059, 1.63, 0.94,
                          single=True, loader="m14sniper", suppressed="snipersilenced"),
    "m21classic": Profile("barrett", "M21", "bw_m21classic", "bw_m21classic", "m14ebr", "m14sniper", "bw_m21classic",
                          10, 204, 70, 70, 4000, 5000, 400, 2500, 3059, 1.78, 0.949,
                          single=True, loader="m14sniper", suppressed="snipersilenced"),
    "g3": Profile("fal", "G3", "bw_g3", "bw_g3", "fal", "g3", "bw_g3",
                  20, 148, 51, 36, 1040, 2200, 263, 2340, 3020, 1.48, 0.94, single=True, loader="g3"),
    "m4classic": Profile("m4", "M4 Carbine", "bw_m4classic", "bw_m4classic", "m4", "m4carbine", "bw_m4classic",
                         30, 78, 31, 22, 948, 1910, 233, 2090, 2520, .919, .971,
                         loader="m4carbine", extended=45),
    "m16classic": Profile("m16", "M16", "bw_m16classic", "bw_m16classic", "m4", "m16", "bw_m16classic",
                          30, 65, 38, 27, 1050, 2210, 257, 2250, 2710, 1.01, .953,
                          loader="m4carbine", extended=45, burst=3),
    "g36c": Profile("m4", "G36C", "bw_g36c", "bw_g36c", "m4", "g36c", "bw_g36c",
                    30, 82, 36, 23, 835, 1920, 248, 2060, 2470, 1.06, 0.96, loader="g36"),
    "mp44": Profile("fal", "MP44", "bw_mp44", "bw_mp44", "fal", "mp44", "bw_mp44",
                    30, 111, 44, 31, 975, 2030, 283, 2340, 3020, 1.37, 0.937, loader="mp44"),
    "skorpion": Profile("mp5k", "Skorpion", "bw_skorpion", "bw_skorpion", "mp5_grip", "skorpion", "bw_skorpion",
                        20, 72, 43, 16, 348, 843, 164, 2170, 2780, 0.914, 1.0, loader="skorpion",
                        suppressed="skorpionsd", aspect=2),
    "m60e4": Profile("rpd", "M60E4", "bw_m60e4", "bw_m60e4", "rpd", "m60", "bw_m60e4",
                     100, 110, 44, 35, 1220, 2370, 376, 6070, 6070, 1.33, 0.875,
                     loader="m60", suppressed="lmgsilenced"),
    "m249saw": Profile("m240", "M249 SAW", "bw_m249saw", "bw_m249saw", "m240_hb", "m249saw", "bw_m249saw",
                       100, 73, 33, 28, 1130, 2290, 357, 6340, 6340, 1.12, 0.881,
                       loader="m249saw", suppressed="lmgsilenced"),
    "w1200": Profile("spas12", "W1200", "bw_w1200", "bw_w1200", "spas12_hb", "winch1200", "bw_w1200",
                     7, 250, 36, 7, 236, 675, 225, 516, 516, 1.65, 0.965,
                     single=True, loader="winch1200", suppressed="aa12silenced"),
    "r700": Profile("cheytac", "R700", "bw_r700", "bw_r700", "m40a3", "rem700sniper", "bw_r700",
                    4, 176, 70, 70, 2048, 4600, 407, 435, 435, 1.79, 0.944,
                    single=True, loader="rem700", suppressed="snipersilenced"),
    "l118a": Profile("cheytac", "L118A", "bw_l118a", "bw_l118a", "cheytac", "aw50sniper", "bw_l118a",
                     5, 233, 70, 70, 2160, 4880, 394, 2267, 3867, 1.71, 0.948,
                     single=True, loader="aw50sniper", suppressed="snipersilenced"),
    "stakeout": Profile("spas12", "Stakeout", "bw_stakeout", "bw_stakeout", "spas12_hb", "shotgunattach", "bw_stakeout",
                        4, 192, 40, 6, 178, 562, 200, 516, 516, 1.7, 0.994,
                        single=True, loader="winch1200", suppressed="aa12silenced"),
    "r870": Profile("spas12", "Remington 870 MCS", "bw_r870", "bw_r870", "spas12_hb", "m1014", "bw_r870",
                    8, 226, 32, 8, 263, 730, 250, 516, 516, 1.56, 0.948,
                    single=True, loader="winch1200", suppressed="aa12silenced", extended=11),
    "l96a1": Profile("cheytac", "L96A1", "bw_l96a1", "bw_l96a1", "cheytac", "m40a3sniper", "bw_l96a1",
                     5, 233, 73, 73, 2110, 4730, 400, 2267, 3867, 1.86, 0.932,
                     single=True, loader="m40a3sniper", suppressed="snipersilenced", extended=10),
    "mp7": Profile("uzi", "MP7", "bw_mp7", "bw_mp7", "miniuzi", "fnp90", "bw_mp7",
                    40, 67, 34, 20, 529, 1350, 185, 2290, 3140, 0.83, 1,
                    loader="miniuzi", suppressed="fnp90silenced", aspect=2),
    "pm9": Profile("uzi", "PM-9", "bw_pm9", "bw_pm9", "miniuzi", "miniuzi", "bw_pm9",
                    32, 55, 32, 17, 413, 1023, 176, 2235, 3079, 1.21, 1,
                    loader="miniuzi", suppressed="miniuzisd", aspect=2),
    "fulluzi": Profile("uzi", "Uzi", "bw_fulluzi", "bw_fulluzi", "miniuzi", "miniuzi", "bw_fulluzi",
                       32, 92, 35, 18, 535, 1260, 187, 2240, 3010, 0.91, 1,
                       loader="miniuzi", suppressed="miniuzisd", extended=48),
    "mac11": Profile("uzi", "MAC11", "bw_mac11", "bw_mac11", "miniuzi", "pp2000", "bw_mac11",
                    20, 64, 30, 20, 381, 976, 157, 2130, 3030, 1.01, 1,
                    loader="miniuzi", suppressed="mp5sd", aspect=2),
    "pm63": Profile("uzi", "PM63", "bw_pm63", "bw_pm63", "miniuzi", "skorpion", "bw_pm63",
                    20, 64, 29, 18, 451, 1138, 169, 2210, 3125, 0.85, 1,
                    loader="miniuzi", suppressed="skorpionsd", aspect=2),
    "msmc": Profile("uzi", "MSMC", "bw_msmc", "bw_msmc", "miniuzi", "ump45", "bw_msmc",
                    30, 80, 37, 21, 597, 1494, 195, 2310, 3160, 1.13, 0.99,
                    loader="miniuzi", suppressed="mp5sd", aspect=2, extended=40),
    "mpl": Profile("mp5k", "MPL", "bw_mpl", "bw_mpl", "mp5_grip", "miniuzi", "bw_mpl",
                   32, 64, 33, 18, 484, 1216, 186, 2257, 2880, 0.931, 1,
                   loader="mp5", suppressed="miniuzisd", aspect=2),
    "kiparis": Profile("mp5k", "Kiparis", "bw_kiparis", "bw_kiparis", "mp5_grip", "skorpion", "bw_kiparis",
                       20, 64, 32, 21, 466, 1088, 149, 2000, 2680, 1.013, 1,
                       loader="mp5", suppressed="skorpionsd", aspect=2),
    "spectre": Profile("mp5k", "Spectre", "bw_spectre", "bw_spectre", "mp5_grip", "mp5", "bw_spectre",
                       30, 64, 30, 17, 495, 1190, 166, 2170, 2780, 0.837, 1,
                       loader="mp5", suppressed="mp5sd", aspect=2),
    "pp90m1": Profile("mp5k", "PP90M1", "bw_pp90m1", "bw_pp90m1", "mp5_grip", "pp2000", "bw_pp90m1",
                      36, 60, 35, 17, 420, 940, 169, 2310, 3020, 1.133, 1,
                      loader="mp5", suppressed="fnp90silenced", aspect=2),
    "evo": Profile("mp5k", "Skorpion EVO", "bw_evo", "bw_evo", "mp5_grip", "kriss", "bw_evo",
                   32, 48, 31, 16, 374, 919, 173, 2100, 2810, 1.376, 1,
                   loader="mp5", suppressed="mp5sd", aspect=2, extended=42),
    "pdw57": Profile("p90", "PDW-57", "bw_pdw57", "bw_pdw57", "p90", "fnp90", "bw_pdw57",
                     50, 80, 34, 19, 492, 1294, 198, 2870, 3450, 0.954, 0.991,
                     loader="p90", suppressed="fnp90silenced", aspect=2, extended=65),
    "chicom": Profile("mp5k", "Chicom CQB", "bw_chicom", "bw_chicom", "tavor_hb_open", "tavor", "bw_chicom",
                      36, 48, 33, 18, 544, 1218, 164, 2300, 2890, 1.067, 1,
                      loader="m4carbine", suppressed="mp5sd", aspect=2, extended=48, burst=3),
    "asp": Profile("usp", "ASP", "bw_asp", "bw_asp", "usp", "m9", "bw_asp",
                    7, 64, 33, 18, 425, 970, 124, 1455, 1780, 0.81, 1,
                    single=True, loader="m9", suppressed="usp45sd", aspect=2),
    "makarov": Profile("usp", "Makarov", "bw_makarov", "bw_makarov", "usp", "usp45", "bw_makarov",
                        8, 96, 39, 20, 418, 998, 142, 1500, 1840, 0.88, 1,
                        single=True, loader="usp45", suppressed="usp45sd", aspect=2),
    "cz75": Profile("beretta", "CZ75", "bw_cz75", "bw_cz75", "beretta", "m9", "bw_cz75",
                     12, 96, 40, 20, 490, 1230, 144, 1570, 1897, 1.08, 1,
                     single=True, loader="m9", suppressed="usp45sd", aspect=2),
    "p99": Profile("usp", "P99", "bw_p99", "bw_p99", "usp", "usp45", "bw_p99",
                    12, 109, 42, 19, 450, 1120, 139, 1450, 1830, 0.93, 1,
                    single=True, loader="usp45", suppressed="usp45sd", aspect=2),
    "fiveseven": Profile("usp", "Five-seven", "bw_fiveseven", "bw_fiveseven", "usp", "m9", "bw_fiveseven",
                          20, 80, 33, 18, 498, 1100, 152, 1620, 1990, 0.78, 1,
                          single=True, loader="m9", suppressed="usp45sd", aspect=2),
    "tac45": Profile("usp", "TAC-45", "bw_tac45", "bw_tac45", "usp", "m1911colt45", "bw_tac45",
                      10, 96, 52, 22, 295, 876, 164, 1660, 1990, 1.56, 1,
                      single=True, loader="usp45", suppressed="usp45sd", aspect=2, extended=14),
    "python": Profile("coltanaconda", "Python", "bw_python", "bw_python", "coltanaconda", "anaconda", "bw_python",
                       6, 169, 57, 38, 575, 1337, 168, 2880, 2880, 1.84, 1,
                       single=True, aspect=2),
    "mp412": Profile("coltanaconda", "MP412", "bw_mp412", "bw_mp412", "coltanaconda", "anacondashepard", "bw_mp412",
                      6, 142, 54, 32, 534, 1138, 159, 2570, 2570, 1.58, 1,
                      single=True, aspect=2),
    "executioner": Profile("coltanaconda", "Executioner", "bw_executioner", "bw_executioner", "coltanaconda", "deserteagle", "bw_executioner",
                            5, 205, 20, 5, 131, 428, 172, 2970, 2970, 1.81, 1,
                            single=True, aspect=2),
    "b23r": Profile("beretta393", "B23R", "bw_b23r", "bw_b23r", "beretta393", "m9", "bw_b23r",
                     15, 65, 33, 17, 448, 1189, 151, 1790, 2010, 0.91, 1,
                     loader="m9", suppressed="mp5sd", aspect=2, extended=21, burst=3),
    "kap40": Profile("glock", "KAP-40", "bw_kap40", "bw_kap40", "glock", "glock", "bw_kap40",
                      15, 64, 31, 17, 326, 822, 149, 1890, 2430, 1.12, 1,
                      loader="usp45", suppressed="mp5sd", aspect=2, extended=20),
    "fmg9": Profile("glock", "FMG9", "bw_fmg9", "bw_fmg9", "glock", "pp2000", "bw_fmg9",
                     36, 60, 30, 16, 317, 842, 179, 2170, 2630, 1.37, 1,
                     loader="miniuzi", suppressed="mp5sd"),
    "m27": Profile("m4", "M27", "bw_m27", "bw_m27", "m4", "m4carbine", "bw_m27",
                    30, 80, 33, 23, 934, 2031, 222, 2040, 2360, 0.89, 0.967,
                    loader="m4carbine", extended=40),
    "enfield": Profile("tavor", "Enfield", "bw_enfield", "bw_enfield", "tavor_hb_open", "tavor", "bw_enfield",
                        30, 80, 35, 25, 845, 1850, 204, 2170, 2820, 1.04, 0.972,
                        loader="m4carbine"),
    "type25": Profile("tavor", "Type 25", "bw_type25", "bw_type25", "tavor_hb_open", "fn2000", "bw_type25",
                       30, 64, 33, 21, 771, 1776, 187, 2090, 2720, 1.128, 0.981,
                       loader="m4carbine", extended=40),
    "swat556": Profile("m4", "SWAT-556", "bw_swat556", "bw_swat556", "m4", "m16", "bw_swat556",
                        30, 64, 39, 26, 913, 1966, 241, 2190, 2470, 0.946, 0.956,
                        loader="m4carbine", extended=39, burst=3),
    "fad": Profile("tavor", "FAD", "bw_fad", "bw_fad", "tavor_hb_open", "tavor", "bw_fad",
                    40, 60, 30, 22, 812, 1839, 211, 2470, 3010, 1.063, 0.953,
                    loader="m4carbine"),
    "type95": Profile("famas", "Type 95", "bw_type95", "bw_type95", "famas", "famas", "bw_type95",
                       30, 60, 47, 24, 671, 1623, 238, 2700, 3250, 1.241, 0.944,
                       loader="m16", burst=3),
    "galil": Profile("scar", "Galil", "bw_galil", "bw_galil", "ak47_tac", "ak47", "bw_galil",
                      35, 80, 41, 28, 977, 1970, 262, 2670, 3510, 1.174, 0.937,
                      loader="ak47", extended=50),
    "cm901": Profile("scar", "CM901", "bw_cm901", "bw_cm901", "scar_h", "scar", "bw_cm901",
                      30, 90, 45, 29, 1016, 2009, 276, 2680, 3260, 1.246, 0.929,
                      loader="m4carbine"),
    "smr": Profile("tavor", "SMR", "bw_smr", "bw_smr", "tavor_hb_open", "fnfal", "bw_smr",
                    20, 112, 54, 38, 1297, 2233, 283, 2490, 3030, 1.36, 0.931,
                    single=True, loader="m4carbine", extended=26),
    "m8a1": Profile("m4", "M8A1", "bw_m8a1", "bw_m8a1", "m4", "g36c", "bw_m8a1",
                     32, 48, 33, 23, 857, 1971, 232, 2120, 2490, 0.986, 0.959,
                     loader="m4carbine", extended=40, burst=4),
    "an94": Profile("scar", "AN-94", "bw_an94", "bw_an94", "ak47_tac", "ak74", "bw_an94",
                     30, 96, 44, 28, 938, 1988, 246, 2540, 3380, 1.158, 0.949,
                     loader="ak47", extended=40),
    "g11": Profile("tavor", "G11", "bw_g11", "bw_g11", "p90", "famas", "bw_g11",
                    48, 34, 35, 25, 1003, 2005, 247, 3100, 3630, 0.808, 0.943,
                    loader="p90", burst=3),
    "psg1": Profile("barrett", "PSG1", "bw_psg1", "bw_psg1", "m14ebr", "dragunovsniper", "bw_psg1",
                    5, 257, 70, 70, 2150, 4210, 377, 2667, 3500, 1.56, 0.949,
                    single=True, loader="dragunovsniper", suppressed="snipersilenced", extended=10),
    "ballista": Profile("cheytac", "Ballista", "bw_ballista", "bw_ballista", "cheytac", "rem700sniper", "bw_ballista",
                        7, 206, 70, 70, 2240, 4150, 355, 2267, 3867, 1.66, 0.958,
                        single=True, loader="rem700", suppressed="snipersilenced"),
    "as50": Profile("barrett", "AS50", "bw_as50", "bw_as50", "barrett", "aw50sniper", "bw_as50",
                    5, 321, 72, 72, 2400, 5050, 427, 3917, 4250, 2.38, 0.889,
                    single=True, loader="aw50sniper", suppressed="snipersilenced", extended=10),
    "svuas": Profile("wa2000", "SVU-AS", "bw_svuas", "bw_svuas", "wa2000_hb_open", "wa2000", "bw_svuas",
                     12, 176, 54, 51, 1623, 4635, 337, 3267, 3867, 1.24, 0.963,
                     single=True, loader="dragunovsniper", suppressed="snipersilenced"),
    "msr": Profile("cheytac", "MSR", "bw_msr", "bw_msr", "cheytac", "cheytac", "bw_msr",
                   5, 212, 72, 72, 2310, 4880, 379, 2267, 3867, 1.83, 0.947,
                   single=True, loader="aw50sniper", suppressed="snipersilenced", extended=10),
    "rsass": Profile("barrett", "RSASS", "bw_rsass", "bw_rsass", "m14ebr", "m14sniper", "bw_rsass",
                     20, 156, 56, 52, 1982, 4325, 362, 2667, 3500, 1.33, 0.931,
                     single=True, loader="m14sniper", suppressed="snipersilenced"),
    "dsr50": Profile("cheytac", "DSR-50", "bw_dsr50", "bw_dsr50", "wa2000_hb_open", "m82sniper", "bw_dsr50",
                     5, 257, 77, 77, 2630, 5160, 431, 3267, 3867, 2.04, 0.91,
                     single=True, loader="m82", suppressed="snipersilenced"),
    "xpr50": Profile("barrett", "XPR-50", "bw_xpr50", "bw_xpr50", "barrett", "barrett", "bw_xpr50",
                     8, 242, 70, 70, 2139, 4444, 408, 3917, 4250, 2.261, 0.922,
                     single=True, loader="m82", suppressed="snipersilenced"),
    "hk21": Profile("sa80", "HK21", "bw_hk21", "bw_hk21", "fal", "g3", "bw_hk21",
                    30, 80, 40, 37, 1365, 2590, 336, 2700, 3267, 1.052, 0.901,
                    loader="g3", suppressed="lmgsilenced", extended=60),
    "rpk": Profile("sa80", "RPK", "bw_rpk", "bw_rpk", "ak47_tac", "ak47", "bw_rpk",
                   40, 80, 42, 36, 1300, 2555, 321, 2767, 3533, 1.368, 0.915,
                   loader="ak47", suppressed="lmgsilenced", extended=80),
    "mk48": Profile("rpd", "Mk 48", "bw_mk48", "bw_mk48", "m240_hb", "m240", "bw_mk48",
                    100, 96, 44, 32, 1580, 3580, 393, 6340, 6340, 0.929, 0.851,
                    loader="m249saw", suppressed="lmgsilenced", extended=135),
    "qbb": Profile("sa80", "QBB LSW", "bw_qbb", "bw_qbb", "sa80lmg", "sa80", "bw_qbb",
                   75, 64, 35, 24, 1120, 2340, 327, 3767, 3767, 1.271, 0.917,
                   loader="g36", suppressed="lmgsilenced", extended=100),
    "mg36": Profile("sa80", "MG36", "bw_mg36", "bw_mg36", "m4", "g36c", "bw_mg36",
                    100, 78, 38, 28, 1250, 2640, 359, 2033, 2333, 1.166, 0.896,
                    loader="g36", suppressed="lmgsilenced"),
    "m60": Profile("rpd", "M60", "bw_m60", "bw_m60", "rpd", "m60", "bw_m60",
                   100, 112, 50, 37, 1122, 2498, 405, 6070, 6070, 1.638, 0.839,
                   loader="m60", suppressed="lmgsilenced", extended=200),
    "pkp": Profile("rpd", "PKP Pecheneg", "bw_pkp", "bw_pkp", "rpd", "degtyarev_rpd", "bw_pkp",
                   100, 85, 40, 31, 1516, 3140, 383, 6070, 6070, 1.26, 0.859,
                   loader="rpd", suppressed="lmgsilenced"),
    "mk46": Profile("m240", "MK46", "bw_mk46", "bw_mk46", "m240_hb", "m249saw", "bw_mk46",
                    100, 70, 34, 25, 1324, 2504, 348, 6340, 6340, 1.217, 0.898,
                    loader="m249saw", suppressed="lmgsilenced"),
    "lsat": Profile("m240", "LSAT", "bw_lsat", "bw_lsat", "m240_hb", "mg4", "bw_lsat",
                    100, 80, 39, 26, 1370, 2870, 359, 6340, 6340, 0.946, 0.893,
                    loader="m249saw", suppressed="lmgsilenced", extended=135),
    "stoner63": Profile("sa80", "Stoner63", "bw_stoner63", "bw_stoner63", "m4", "m4carbine", "bw_stoner63",
                        30, 64, 38, 30, 1195, 2445, 324, 2033, 2333, 1.245, 0.921,
                        loader="m4carbine", suppressed="lmgsilenced", extended=60),
    "hamr": Profile("sa80", "HAMR", "bw_hamr", "bw_hamr", "scar_h", "scar", "bw_hamr",
                    75, 89, 40, 28, 1249, 2710, 334, 2800, 3367, 1.104, 0.912,
                    loader="g36", suppressed="lmgsilenced", extended=100),
    "usas12": Profile("aa12", "USAS 12", "bw_usas12", "bw_usas12", "aa12", "aa12", "bw_usas12",
                      6, 168, 26, 6, 304, 707, 237, 2290, 2984, 1.335, 0.944,
                      loader="m4benelli", suppressed="aa12silenced"),
    "ksg12": Profile("spas12", "KSG 12", "bw_ksg12", "bw_ksg12", "spas12_hb", "winch1200", "bw_ksg12",
                     12, 177, 28, 8, 343, 792, 255, 488, 488, 1.22, 0.959,
                     single=True, loader="winch1200", suppressed="aa12silenced", extended=16),
    "s12": Profile("aa12", "S12", "bw_s12", "bw_s12", "aa12", "shotgunattach", "bw_s12",
                   10, 206, 27, 7, 320, 711, 224, 2206, 2875, 1.22, 0.976,
                   single=True, loader="m4benelli", suppressed="aa12silenced", extended=14),
    "olympia": Profile("ranger", "Olympia", "bw_olympia", "bw_olympia", "ranger", "ranger", "bw_olympia",
                       2, 215, 34, 11, 330, 799, 228, 3060, 3060, 1.93, 0.978,
                       single=True, loader="winch1200", extended=2),
    "hs10": Profile("m1014", "HS10", "bw_hs10", "bw_hs10", "benellim4", "m1014", "bw_hs10",
                    4, 191, 27, 6, 304, 693, 193, 453, 453, 1.19, 0.998,
                    single=True, loader="m4benelli", suppressed="aa12silenced"),
    "ksg": Profile("spas12", "KSG", "bw_ksg", "bw_ksg", "spas12_hb", "m1014", "bw_ksg",
                   14, 182, 147, 56, 661, 1466, 255, 505, 505, 1.564, 0.965,
                   single=True, loader="winch1200", suppressed="aa12silenced", extended=20),
    "m1216": Profile("aa12", "M1216", "bw_m1216", "bw_m1216", "aa12", "aa12", "bw_m1216",
                     16, 128, 24, 5, 277, 667, 231, 2494, 3250, 1.301, 0.944,
                     loader="m4benelli", suppressed="aa12silenced", extended=20, burst=4),
}
OPTICS = {"acog": "acog_2", "reflex": "red_dot", "eotech": "eotech", "thermal": "thermal_scope"}
EXTRAS = {
    "mp5k": "", "tmp": "", "m4": "heartbeat m203 shotgun sight_off",
    "tavor": "heartbeat m203 shotgun tavor_scope",
    "famas": "heartbeat m203 shotgun sight_off tape",
    "aug": "heartbeat foregrip steyr_scope",
    "fal": "heartbeat m203 shotgun",
    "scar": "foregrip heartbeat m203 shotgun sight_off",
    "kriss": "sight_off",
    "masada": "heartbeat m203 shotgun front_sight_off",
    "m21": "foregrip heartbeat m14ebr_scope",
}


# Preserve every previously selectable attachment and both orders of each
# pair when a mounted weapon receives an independently articulated model.
FULL_KITS = {"bw_scar556", "bw_scar30", "bw_mp5compact", "bw_mp932", "bw_vectorfast",
             "bw_famasauto", "bw_augrifle", "bw_tavorcqb",
             "bw_falauto", "bw_acr68", "bw_m4commando", "bw_m14ebr"}


def profile_options(info: Profile) -> tuple[str, ...]:
    """Selectable mounts in menu order. Challenge checks stay with IW4."""
    if info.authored and info.view not in FULL_KITS:
        if info.view == "bw_g11":
            return ("reflex", "fmj")
        if info.platform in {"coltanaconda", "ranger"}:
            return ("fmj",)
        if info.platform in {"usp", "cheytac", "beretta", "barrett", "wa2000"}:
            return ("fmj", "silencer", "xmags")
        return ("reflex", "silencer", "fmj", "xmags")
    if info.platform == "tmp":
        return ("reflex", "eotech", "silencer", "fmj", "xmags")
    if info.platform == "m21":
        return ("silencer", "fmj", "heartbeat", "thermal", "xmags")
    options = ["reflex", "silencer", "acog", "fmj", "eotech"]
    if info.platform in {"kriss", "mp5k"}:
        options.insert(0, "rof")
    else:
        if info.platform == "aug":
            options.insert(0, "grip")
        options.append("heartbeat")
    return (*options, "thermal", "xmags")


def hide_tags(info: Profile, optics: str | None, attachments: tuple[str, ...]) -> str:
    # Each weapon model is a set of independently visible parts. Align
    # the attachment with the matching optic animation and folding sights.
    gun = info.platform
    if info.authored:
        hidden = ["tag_" + tag for tag in ("silencer", "xmags")
                  if tag in profile_options(info) and tag not in attachments]
        if info.view in {"bw_rpk", "bw_hk21", "bw_hamr", "bw_qbb", "bw_mg36"} and "xmags" in attachments:
            hidden.append("tag_box_feed")
        if info.animation == "fal":
            if "xmags" not in attachments:
                hidden.append("tag_xmags_02")
            elif info.view == "bw_hk21":
                hidden.append("tag_box_feed_02")
        if "reflex" in profile_options(info):
            hidden.append("tag_sight_on" if optics else "tag_red_dot")
            if optics and info.view in {"bw_m249saw", "bw_mk46", "bw_mk48", "bw_lsat"}:
                # The moving aperture and fixed post use independent joints.
                hidden.append("tag_rear_sight")
        if info.view in FULL_KITS:
            hidden.extend("tag_" + tag for item, tag in OPTICS.items()
                          if item != "reflex" and item in profile_options(info) and item != optics)
            if "reflex" in profile_options(info) and optics and optics != "reflex":
                hidden.append("tag_red_dot")
            if "grip" in profile_options(info):
                hidden.append("tag_grip_folded" if "grip" in attachments else "tag_foregrip")
            if "heartbeat" in profile_options(info) and "heartbeat" not in attachments:
                hidden.extend(("tag_heartbeat", "tag_motion_tracker"))
            if info.platform == "m21" and optics != "acog":
                hidden.append("tag_acog_2")
        return "\n".join(hidden)
    hidden = set(EXTRAS[gun].split()) | {"thermal_scope", "acog_2"}
    if gun == "tmp":
        hidden.clear()
    if gun != "m21":
        hidden.update(("red_dot", "eotech"))
    if "silencer" not in attachments:
        hidden.add("silencer")
    if "heartbeat" in attachments:
        hidden.discard("heartbeat")
        if gun == "masada":
            hidden.discard("front_sight_off")
    if "grip" in attachments:
        hidden.discard("foregrip")
    if optics:
        mount = "tavor_scope" if (gun, optics) == ("tavor", "reflex") else OPTICS[optics]
        hidden.discard(mount)
        hidden.discard("sight_off")
        if gun == "masada":
            hidden.discard("front_sight_off")
            hidden.update(("front_sight_on", "rear_sight"))
        elif gun not in {"m21", "tmp"} and (gun, optics) not in {
                ("aug", "eotech"), ("aug", "thermal"), ("fal", "thermal")}:
            hidden.add("sight_on")
    return "\n".join("tag_" + tag for tag in sorted(hidden))


def animations(info: Profile, optics: str | None, attachments: tuple[str, ...]) -> dict:
    # Mastery stays with the platform even when a different mounted hand
    # set is a closer match for the magazine position or charging handle.
    weapon = {"tavor_hb_open": "tavor", "ak47_tac": "ak47", "p90": "p90", "sa80lmg": "sa80",
              "m4": "m4", "scar_h": "scar", "fal": "fal", "rpd": "rpd", "m240_hb": "m240"}.get(
                  info.animation, info.platform)
    family = "viewmodel_" + info.animation + "_"
    aim = "viewmodel_tavor_ads" if weapon == "tavor" else family + "ads"
    if optics:
        if weapon == "tavor":
            aim = "viewmodel_tavor_" + ("mars" if optics == "reflex" else optics) + "_ads"
        elif weapon == "mp5k" and optics != "reflex":
            aim = "viewmodel_mp5_" + optics + "_ads"
        elif weapon in {"masada", "kriss", "scar"} or (weapon, optics) == ("fal", "acog"):
            aim = "viewmodel_" + ("masada" if weapon == "masada" else info.animation) + "_ads_" + optics
        else:
            mount = "scope" if (weapon, optics) == ("aug", "acog") else optics
            aim = family + mount + "_ads"
    aimed_fire = "fire_ads" if weapon in {"fal", "m21"} else "ads_fire"
    names = {
        "idle": "idle", "fire": "fire", "lastShot": "fire_last" if weapon == "m21" else "fire",
        "reload": "reload", "reloadEmpty": "reload_empty_alt" if weapon == "scar" else "reload_empty",
        "raise": "pullout", "drop": "putaway", "firstRaise": "pullout",
        "quickRaise": "pullout", "quickDrop": "putaway", "emptyRaise": "pullout", "emptyDrop": "putaway",
        "sprintIn": "sprint_in", "sprintLoop": "sprint_loop", "sprintOut": "sprint_out",
        "adsFire": aimed_fire, "adsLastShot": aimed_fire,
    }
    if weapon == "ak47":
        names.update(firstRaise="first_time_pullout", quickRaise="pullout_quick", quickDrop="putaway_quick")
    if weapon == "beretta":
        names.update(lastShot="lastfire", adsLastShot="lastfire", adsFire="fire_ads",
                     reloadEmpty="reload_empty2", emptyRaise="pullout_empty", emptyDrop="putaway_empty")
    if weapon == "coltanaconda":
        names["reloadEmpty"] = "reload"
    if weapon == "glock" and optics:
        names.update(adsFire="sight_ads_fire", adsLastShot="sight_ads_fire")
    if weapon == "beretta393":
        names.update(adsFire="fire_ads", adsLastShot="fire_ads_last")
    if weapon == "uzi":
        names["reloadEmpty"] = "attachment_reload_empty"
        if optics:
            names.update(adsFire="reflex_ads_fire", adsLastShot="reflex_ads_fire")
    if info.animation == "m14ebr" and info.platform != "m21":
        # The scoped and ACOG grips use separate shoulder transitions.
        aim = "viewmodel_m14ebr_scope_ads"
        names.update(adsFire="fire_ads", adsLastShot="fire_ads", lastShot="fire_last",
                     firstRaise="pullout_first", quickRaise="pullout_fast")
    elif info.animation == "barrett":
        names.update(adsFire="fire", adsLastShot="fire",
                     quickRaise="pullout_quick", quickDrop="putaway_quick")
    elif info.animation == "wa2000_hb_open":
        aim = "viewmodel_wa2000_ads"
        names.update(adsFire="fire", adsLastShot="fire", firstRaise="first_time_pullout",
                     quickRaise="quick_pullout", quickDrop="quick_putaway")
    elif info.animation == "cheytac":
        names.update(quickRaise="pullout_quick", quickDrop="putaway_quick",
                     adsFire="fire_ads", adsLastShot="fire_ads",
                     rechamber="rechamber", adsRechamber="rechamber_ads")
    elif weapon in {"aa12", "m1014"}:
        if info.view in {"bw_s12", "bw_m1216"} and not optics:
            aim = "viewmodel_benellim4_ads"
        names.update(adsFire="fire_ads", adsLastShot="fire_ads", lastShot="fire_last",
                     quickRaise="pullout_quick", quickDrop="putaway_quick")
        if weapon == "m1014":
            names.update(reloadStart="reload_intro", reload="reload_loop", reloadEmpty="reload_loop",
                         reloadEnd="reload_out")
    elif weapon == "ranger":
        aim = "viewmodel_benellim4_ads"
        names.update(adsFire="fire", adsLastShot="fire", reloadEmpty="reload")
    elif weapon in {"spas12", "cheytac"}:
        pump = weapon == "spas12"
        if pump:
            aim = "viewmodel_spas12_" + ("reddot_" if optics else "") + "ads"
        names.update(quickRaise="pullout_quick", quickDrop="putaway_quick",
                     reload="reload_loop", reloadEmpty="reload_loop", reloadEnd="reload_out",
                     reloadStart="reload_in" if pump else "reload_intro",
                     rechamber="rechamber", adsRechamber="ads_rechamber" if pump else "rechamber")
        if not pump:
            names.update(adsFire="fire", adsLastShot="fire")
    if weapon == "sa80":
        aim = "viewmodel_sa80lmg_reflex_ads" if optics else "viewmodel_sa80_ads"
        names.update(firstRaise="first_time_pullout", reload="reload_empty", reloadEmpty="reload_empty",
                     adsFire="scope_ads_fire", adsLastShot="scope_ads_fire")
    if weapon in {"rpd", "m240"}:
        # The M240 exposes the base iron and optic transitions separately
        # from its idle, fire and reload set. Each belt has a single reload.
        aim = "viewmodel_" + weapon + ("_" + optics if optics else "") + "_ads"
        names["reload"] = names["reloadEmpty"] = "attachment_reload" if weapon == "rpd" else "reload"
    if weapon == "usp":
        names.update(quickRaise="pullout1", firstRaise="pullout1", emptyRaise="pullout1",
                     lastShot="lastfire", adsLastShot="lastfire", adsFire="fire_ads")
        names["raise"] = "pullout1"
    if weapon in {"aug", "m21"}:
        names["firstRaise"] = "pullout_first"
    if weapon in {"kriss", "scar", "masada", "m4", "mp5k", "tavor", "p90"}:
        names["firstRaise"] = "first_time_pullout"
    if "grip" in attachments:
        family = "viewmodel_aug_grip_"
        names["firstRaise"] = "pullout"
    if "heartbeat" in attachments:
        if weapon == "scar":
            names.update(firstRaise="first_time_pullout_heartbeat", reloadEmpty="reload_empty_heartbeat")
        elif weapon in {"famas", "fal", "aug"} and "grip" not in attachments:
            names["reloadEmpty"] = "hb_reload_empty"
    result = {key + "Anim": family + name for key, name in names.items()}
    result.update(adsUpAnim=aim + "_up", adsDownAnim=aim + "_down",
                  meleeAnim="viewmodel_knife_melee_slice", meleeChargeAnim="viewmodel_knife_melee_stab")
    return result


def models(info: Profile) -> dict:
    view = {"aug": "steyr", "masada": "magpul_masada"}.get(info.platform, info.view)
    world = {"famas": "famas_f1", "aug": "steyr", "masada": "magpul_masada",
             "m21": "m14ebr"}.get(info.platform, info.world)
    art = {"handModel": "viewmodel_base_viewhands", "gunModel": "viewmodel_" + info.view,
           "worldModel": "weapon_" + info.world}
    if info.platform in {"usp", "tmp", "spas12", "beretta", "coltanaconda", "beretta393", "glock",
                         "aa12", "m1014", "ranger"}:
        return art
    if info.authored:
        view, world = info.view, info.world
    for num, camo in enumerate(CAMO, 2):
        art[f"gunModel{num}"] = f"viewmodel_{view}_{camo}"
        art[f"worldModel{num}"] = f"weapon_{world}_{camo}"
    return art


def long_gun(w, info, quiet):
    """Configure manual cycling separately from the ammunition feed."""
    pump = info.platform == "spas12"
    w.update(dropAmmoMin=1, dropAmmoMax=9, emptyFireSound="weap_dryfire_rifle_npc",
             emptyFireSoundPlayer="weap_dryfire_rifle_plr")
    if info.animation == "m14ebr":
        w.update(raiseTime=967, dropTime=833, quickRaiseTime=637, quickDropTime=671)
    elif info.animation == "barrett":
        w.update(raiseTime=1625, dropTime=1167, quickRaiseTime=851, quickDropTime=733)
    elif info.animation == "wa2000_hb_open":
        w.update(raiseTime=1333, dropTime=1333, quickRaiseTime=703, quickDropTime=737)
    if info.cycle_ms:
        w.update(boltAction=1)
    if info.view == "bw_dsr50":
        # The rear feed stays on the WA2000 hand set. Only the shot cycle
        # drives the independent handle with the bolt rifle track.
        w.update(rechamberTime=info.cycle_ms, rechamberBoltTime=409, rechamberWhileAds=1,
                 rechamberSound="weap_m40a3sniper_rechamber_npc",
                 rechamberAnim="viewmodel_cheytac_rechamber",
                 adsRechamberAnim="viewmodel_cheytac_rechamber_ads")
    elif info.animation == "cheytac":
        # The magazine moves on its own joint. The mounted hand track
        # supplies the bolt and magazine sounds on local notetracks.
        w.update(rechamberTime=info.cycle_ms, rechamberBoltTime=409, rechamberWhileAds=1,
                 rechamberSound="weap_m40a3sniper_rechamber_npc",
                 raiseTime=1300, dropTime=1167, quickRaiseTime=667, quickDropTime=833)
    elif info.cycle_ms:
        action = "pump" if pump else "rechamber"
        mount = f"weap_{info.loader}_"
        # The weapon stays empty during the lead-in. Each completed insert owns
        # one round. The bolt or slide closes separately on the way out.
        w.update(segmentedReload=1, reloadStartTime=702 if pump else 687, reloadStartAdd=0,
                 reloadStartAddTime=0, reloadAmmoAdd=1, reloadEndTime=587 if pump else 540,
                 rechamberTime=info.cycle_ms, rechamberBoltTime=252 if pump else 391,
                 rechamberWhileAds=int(pump),
                 reloadSoundPlayer=mount + "loop_plr",
                 reloadEmptySoundPlayer=mount + "loop_plr", reloadStartSoundPlayer=mount + "start_plr",
                 reloadEndSoundPlayer=mount + "end_plr", reloadEndSound=mount + "end_npc",
                 rechamberSound=mount + action + "_npc", rechamberSoundPlayer=mount + action + "_plr",
                 quickDropTime=218, quickRaiseTime=341)
    if pump or info.platform in {"aa12", "m1014", "ranger"}:
        w.update(weaponClass="spread", shotCount=8, rifleBullet=0, ammoCounterClip="Shotgun",
                 impactType="shotgun", penetrateType="small", maxRange=info.range_end, maxDist=info.range_end, fightDist=info.range_start+51,
                 viewShellEjectEffect="shellejects/shotgun_view", worldShellEjectEffect="shellejects/shotgun",
                 hipSpreadStandMin=4.64, hipSpreadDuckedMin=4.12, hipSpreadProneMin=3.67,
                 hipSpreadMax=8.85, hipSpreadFireAdd=1.36, adsSpread=3.29,
                 raiseTime=537, dropTime=392, adsZoomFov=57, adsMoveSpeedScale=.709,
                 aimAssistRange=info.range_end-123, aimAssistRangeAds=info.range_end, lowAmmoWarningThreshold=.19)
        if info.view == "bw_ksg12":
            w.update(adsSpread=3.12, hipSpreadStandMin=4.37)
        elif info.view == "bw_ksg":
            # IW4 spread with one pellet dealt zero damage in the aimed
            # test. Two pellets sometimes dealt twice the intended damage
            # from the hip. Use the single-bullet path, with the shotgun
            # actions, counter, damage curve and SPAS-12 challenge parent.
            w.update(weaponClass="rifle", shotCount=1, impactType="bullet_large",
                     adsSpread=.052, hipSpreadStandMin=3.86,
                     hipSpreadDuckedMin=3.42, hipSpreadProneMin=2.92, adsZoomFov=52,
                     maxRange=2600, maxDist=2600, fightDist=770)
        elif info.view == "bw_olympia":
            w.update(adsSpread=3.95, hipSpreadStandMin=5.1, ammoCounterClip="Shotgun",
                     dropAmmoMin=2, dropAmmoMax=4, dropTime=334, raiseTime=467)
            w.pop("viewShellEjectEffect")
            w.pop("worldShellEjectEffect")
        elif info.view == "bw_hs10":
            w.update(segmentedReload=1, reloadStartTime=805, reloadStartAdd=1,
                     reloadStartAddTime=545, reloadAmmoAdd=1, reloadEndTime=347,
                     reloadEndSound="weap_m4benelli_end_npc",
                     adsSpread=4.13, hipSpreadStandMin=5.35, dropTime=312, raiseTime=477)
        elif info.platform == "aa12":
            w.update(adsSpread=3.78, hipSpreadStandMin=4.83, hipSpreadMax=8.27)
            if info.view == "bw_m1216":
                w.update(adsSpread=4.22, hipSpreadStandMin=5.22, hipSpreadFireAdd=.49)
            if info.view == "bw_usas12":
                w.update(shotCount=9, adsSpread=3.65, adsMoveSpeedScale=.67)
        if info.view == "bw_stakeout":
            w.update(adsSpread=3.68, hipSpreadStandMin=4.95, hipSpreadDuckedMin=4.52)
        if info.view == "bw_r870":
            w.update(adsSpread=2.79, hipSpreadStandMin=4.21, hipSpreadDuckedMin=3.94)
        if not quiet:
            w.update(viewFlashEffect="muzzleflashes/shotgunflash_view", worldFlashEffect="muzzleflashes/shotgunflash")
    else:
        scope = "scope_overlay_m40a3"
        w.update(weaponClass="sniper", playerAnimType="sniper", ammoCounterClip="ShortMagazine",
                 penetrateType="large", impactType="bullet_ap", maxRange=10800, maxDist=10800,
                 fightDist=2530, hipSpreadStandMin=9.51, hipSpreadDuckedMin=8.24,
                 hipSpreadProneMin=6.9, hipSpreadMax=17.32, hipSpreadDuckedMax=14.75,
                 hipSpreadProneMax=12.4, hipSpreadFireAdd=2.3, adsSpread=0, adsMoveSpeedScale=.404,
                 adsIdleAmount=34, adsIdleSpeed=1.026, adsViewBobMult=.32, adsSwayMaxAngle=1.15,
                 adsOverlayShader=scope, adsOverlayShaderLowRes=scope + "_low_res",
                 adsOverlayReticle="crosshair", adsOverlayWidth=512, adsOverlayHeight=512,
                 adsOverlayWidthSplitscreen=512, adsOverlayHeightSplitscreen=512, adsZoomFov=16,
                 adsZoomInFrac=0, adsZoomOutFrac=0, lowAmmoWarningThreshold=.26)
        if quiet:
            w.update(playerDamage=51, damage=51, minPlayerDamage=51, minDamage=51)


def recoil_envelope(info: Profile, family: str, position: str):
    """Separate aim drift from local gun movement, both in IW4 units.

    Each family has a centre, half-range, lateral limit and recovery speed.
    Automatic fire can settle between shots. Sustained aim is balanced for
    the cyclic rate and is independent of the hip-fire model movement.
    """
    ads = position == "ads"
    # Pattern centres are measured per round. Keep rapid bursts compact
    # without erasing the individual weapon's kick or attachment effects.
    cadence = max(0.76, min(1.14, (info.interval / 74) ** 0.5))
    if info.animation == "m79":
        aim = (44, 26, 19, 1700)
        motion = (-21, -13, 12) if ads else (-10, -5, 11)
    elif info.platform == "aug" and info.animation == "m240_hb":
        aim = (10, 44, 54, 1700)
        motion = (5, 14, 8)
    elif family == "smg":
        # A fast SMG can fire the next round before the sights have settled.
        control = min(1.0, cadence)
        aim = (15 * cadence * control, 44 * control, 54 * control, 1680)
        motion = (5, 15, 8) if ads else (26, 35, 21)
    elif family == "mg":
        aim = (17 * cadence, 40, 54, 1660)
        motion = (4, 13, 7) if ads else (5, 16, 8)
    elif family == "sniper":
        if info.platform == "cheytac":
            aim = (29 if ads else 42, 14, 37, 550)
        else:
            aim = (26, 11, 33, 860)
        motion = (0, 0, 0) if ads else (35, 40, 17)
    elif family == "spread" or info.platform == "spas12":
        if info.platform == "aa12":
            aim = (43, 6, 32, 1100)
            motion = (-16, -10, 15) if ads else (17, 26, 17)
        else:
            aim = (48, 5, 28, 1020)
            motion = (20, 26, 14) if ads else (28, 34, 17)
    elif family == "pistol":
        aim = (35, 9, 36, 920)
        motion = (0, 0, 0)
    elif family == "rifle":
        if info.single:
            aim = (16, 26, 32, 1350)
        else:
            aim = ((13 if info.burst else 12) * cadence, 39, 43, 1520)
        motion = (5, 14, 7) if ads else (-9, 5, 6)
    else:
        raise ValueError(f"No recoil profile for {info.label} ({family})")

    pitch, radius, yaw, centre = aim
    low, high, side = motion
    movement = (790, 1800, 33, 35) if ads else (840, 1350, 35, 28)
    if not ads and family in {"smg", "spread", "sniper"}:
        movement = (980, 1250, 90, 85)
    if ads and family == "smg":
        movement = (730, 1800, 36, 14)
    if ads and family == "spread":
        movement = (295, 680, 46, 12)
    return {
        "GunKickPitchMin": low, "GunKickPitchMax": high, "GunKickYawMin": -side, "GunKickYawMax": side,
        "GunKickAccel": movement[0], "GunKickSpeedMax": movement[1],
        "GunKickSpeedDecay": movement[2], "GunKickStaticDecay": movement[3],
        "ViewKickPitchMin": pitch - radius, "ViewKickPitchMax": pitch + radius,
        "ViewKickYawMin": -yaw, "ViewKickYawMax": yaw, "ViewKickCenterSpeed": centre,
    }


def definition(info: Profile, attachments: tuple[str, ...]) -> dict:
    """Materialize one complete profile. Keep optic, timing and audio changes together."""
    gun = info.platform
    smg = gun in {"kriss", "mp5k", "tmp", "uzi", "p90"}
    quiet = "silencer" in attachments
    optic = next((a for a in attachments if a in OPTICS), None)
    if gun == "m21" and not optic:
        optic = "acog"
    shot = info.sound
    if quiet:
        shot = info.suppressed or {"kriss": "fnp90silenced", "mp5k": "mp5sd", "tmp": "mp5sd", "m21": "snipersilenced",
                "usp": "usp45sd",
                "masada": "magpulsilenced"}.get(gun, "m4silenced")
    reload_sound = {"kriss": "mp5", "mp5k": "mp5", "tmp": "mp5", "m21": "m14sniper"}.get(gun, "m4carbine")
    if info.loader:
        reload_sound = "usp45sd" if quiet and gun == "usp" else info.loader
    flash = "muzzleflashes/" + ("m4m203_silencer" if quiet else "rifle_flash_")
    magazine = info.capacity("xmags" in attachments)
    start, reserve = arsenal_reload.ammunition(info)
    w = dict(displayName=info.label, playerAnimType="autorifle", weaponType="bullet",
             weaponClass="smg" if smg else "rifle", penetrateType="medium", penetrateMultiplier=1,
             impactType="bullet_large", inventoryType="primary", fireType="Single Shot" if info.single else "Full Auto",
             offhandClass="None", stance="stand", hideTags=hide_tags(info, optic, attachments))
    if info.burst:
        if info.single or info.burst not in (2, 3, 4):
            raise ValueError(f"Invalid fire selector for {info.label}")
        w["fireType"] = f"{info.burst}-Round Burst"
    w.update(models(info))
    w.update(animations(info, optic, attachments))
    notes = arsenal_reload.player_notes(info)
    if notes:
        w["notetrackSoundMap"] = notes
    w.update(viewFlashEffect=flash if quiet else flash + "view", worldFlashEffect=flash if quiet else flash + "wv",
             silenced=int(quiet), reloadSound=f"weap_{reload_sound}_reload_npc", reloadEmptySound=f"weap_{reload_sound}_reload_npc",
             viewShellEjectEffect="shellejects/rifle_view", worldShellEjectEffect="shellejects/rifle",
             pickupSound="weap_pickup", pickupSoundPlayer="weap_pickup", ammoPickupSound="weap_ammo_pickup",
             fireSound=f"weap_{shot}_fire_npc", fireSoundPlayer=f"weap_{shot}_fire_plr", emptyFireSound="weap_dryfire_smg_npc",
             emptyFireSoundPlayer="weap_dryfire_smg_plr", meleeSwipeSound="melee_swing_small", meleeSwipeSoundPlayer="melee_swing_large",
             raiseSound="weap_raise", raiseSoundPlayer="weap_raise_plr", putawaySound="weap_putaway",
             reticleSide="reticle_side_small", reticleCenterSize=4, reticleSideSize=8, activeReticleType="None",
             hudIcon="hud_icon_" + info.icon, ammoCounterIcon="hud_icon_" + info.icon, killIcon="hud_icon_" + info.icon,
             hudIconRatio="4:1", pickupIconRatio="4:1", ammoCounterIconRatio="4:1", killIconRatio="4:1", dpadIconRatio="4:1",
             ammoCounterClip="Magazine", startAmmo=start, maxAmmo=reserve, clipSize=magazine, inheritsPerks=1,
             shotCount=1, rifleBullet=int(not smg), bulletExplDmgMult=1, bulletExplRadiusMult=1,
             damage=info.near, playerDamage=info.near, meleeDamage=135, minDamage=info.far, minPlayerDamage=info.far,
             maxDamageRange=info.range_start, minDamageRange=info.range_end, fireTime=info.interval, meleeDelay=75, meleeChargeDelay=155,
             meleeTime=620, meleeChargeTime=830, reloadTime=info.reload, reloadEmptyTime=info.empty,
             reloadAddTime=arsenal_reload.seating_ms(info, w["reloadEmptyAnim"]),
             dropTime=570, raiseTime=670, altDropTime=400, altRaiseTime=530, quickDropTime=240, quickRaiseTime=300,
             firstRaiseTime=720, emptyDropTime=555, emptyRaiseTime=650, sprintInTime=250, sprintLoopTime=575, sprintOutTime=265,
             autoAimRange=0, aimAssistRange=1370, aimAssistRangeAds=2070, enemyCrosshairRange=1520, crosshairColorChange=1,
             moveSpeedScale=info.speed, adsMoveSpeedScale=0.67 if smg else 0.45, sprintDurationScale=1, idleCrouchFactor=0.75, idleProneFactor=0.55,
             gunMaxPitch=8, gunMaxYaw=7, swayMaxAngle=4, swayLerpSpeed=7, swayPitchScale=0.06, swayYawScale=0.067,
             swayHorizScale=0.065, swayVertScale=0.065, swayShellShockScale=1.6, adsSwayMaxAngle=2.2, adsSwayLerpSpeed=8,
             adsSwayPitchScale=0.032, adsSwayYawScale=0.034, adsSwayHorizScale=0.032, adsSwayVertScale=0.032,
             aimDownSight=1, noDualWield=1, dropAmmoMin=10, dropAmmoMax=42, ammoDropClipPercentMin=25,
             ammoDropClipPercentMax=85, lowAmmoWarningThreshold=0.24, projExplosionType="grenade", stickiness="Don't stick",
             guidedMissileType="None", adsTransInTime=info.ads, adsTransOutTime=info.ads - 12, adsIdleAmount=2.8, adsIdleSpeed=0.79,
             adsZoomFov=33 if optic == "acog" else 54, adsZoomInFrac=0.48, adsZoomOutFrac=0.45, adsOverlayReticle="none", adsOverlayInterface="None",
             adsBobFactor=0.51, adsViewBobMult=0.55, adsCrosshairInFrac=0.24, adsCrosshairOutFrac=0.73, adsReloadTransTime=180,
             hipSpreadStandMin=3.6, hipSpreadDuckedMin=3, hipSpreadProneMin=2.2, hipSpreadMax=8.5, hipSpreadDuckedMax=7.6,
             hipSpreadProneMax=6.9, hipSpreadDecayRate=5.5, hipSpreadFireAdd=0.95, hipSpreadTurnAdd=0.025, hipSpreadMoveAdd=0.7,
             hipSpreadDuckedDecay=1.15, hipSpreadProneDecay=1.35, hipIdleAmount=40, hipIdleSpeed=1, posMoveRate=6,
             posProneMoveRate=5, posRotRate=9, posProneRotRate=8, standMoveF=-0.65, standMoveU=-1.2, standRotP=1.25,
             standRotR=-2.7, duckedMoveF=-0.45, duckedMoveU=-1.1, duckedRotP=0.85, duckedRotR=-1.9, proneMoveU=-1.7,
             strafeMoveR=-0.48, strafeRotR=-3, duckedOfsU=-0.42, proneOfsU=-1, standMoveMinSpeed=28, standRotMinSpeed=22,
             duckedMoveMinSpeed=21, duckedRotMinSpeed=16, proneMoveMinSpeed=12, proneRotMinSpeed=8,
             maxRange=7240, maxDist=7240, fightDist=1350, pitchConvergenceTime=0.4, yawConvergenceTime=0.41, accuracy=0.7,
             tracerType="smg" if smg else "assaultrifle", fireRumble="assault_fire", meleeImpactRumble="defaultweapon_melee")
    if info.authored:
        symbol = "hud_" + info.icon
        w.update(hudIcon=symbol, ammoCounterIcon=symbol, killIcon=symbol)
        for field in ("hudIconRatio", "pickupIconRatio", "ammoCounterIconRatio", "killIconRatio", "dpadIconRatio"):
            w[field] = f"{info.aspect}:1"
    if gun in {"spas12", "aa12", "m1014", "ranger", "cheytac", "barrett", "wa2000"}:
        long_gun(w, info, quiet)
    if gun in {"rpd", "m240", "sa80"}:
        w.update(playerAnimType="mg", weaponClass="mg", ammoCounterClip="ShortMagazine" if gun == "sa80" else "Beltfed",
                 penetrateType="large", impactType="bullet_ap",
                 adsMoveSpeedScale=0.354, dropTime=650, raiseTime=760,
                 firstRaiseTime=820, emptyRaiseTime=750, emptyDropTime=637, sprintInTime=289,
                 sprintOutTime=325, hipSpreadStandMin=4.88, hipSpreadDuckedMin=3.68,
                 hipSpreadProneMin=2.46, hipSpreadMax=10.4, hipSpreadDuckedMax=8.3,
                 hipSpreadProneMax=6.9, hipSpreadDecayRate=4.42, hipSpreadFireAdd=1.09,
                 adsIdleAmount=3.5, dropAmmoMin=38, dropAmmoMax=121, lowAmmoWarningThreshold=0.16)
    if gun in {"usp", "beretta", "coltanaconda", "beretta393", "glock"}:
        w.update(playerAnimType="pistol", weaponClass="pistol",
                 penetrateType="small", impactType="bullet_small", rifleBullet=0,
                 raiseTime=320, dropTime=250,
                 firstRaiseTime=455, quickRaiseTime=205, quickDropTime=180, emptyRaiseTime=320,
                 emptyDropTime=255, adsMoveSpeedScale=0.85,
                 viewShellEjectEffect="shellejects/pistol_view", worldShellEjectEffect="shellejects/pistol",
                 emptyFireSound="weap_dryfire_pistol_npc", emptyFireSoundPlayer="weap_dryfire_pistol_plr",
                 hipSpreadStandMin=2.3, hipSpreadDuckedMin=1.95, hipSpreadProneMin=1.6,
                 hipSpreadMax=6.9, hipSpreadFireAdd=0.64, hipSpreadDecayRate=6.45, sprintInTime=180,
                 sprintOutTime=190, adsZoomFov=57, tracerType="smg", dropAmmoMin=4, dropAmmoMax=17)
        if not quiet:
            w.update(viewFlashEffect="muzzleflashes/pistolflash_view", worldFlashEffect="muzzleflashes/pistolflash")
    if gun in {"beretta393", "glock"}:
        w.update(weaponClass="smg", adsMoveSpeedScale=.806, hipSpreadStandMin=2.76,
                 hipSpreadMax=7.6, hipSpreadFireAdd=.7, raiseTime=369, dropTime=293,
                 firstRaiseTime=507, quickRaiseTime=223, sprintOutTime=222)
    if gun == "coltanaconda":
        # Brass comes out with the open cylinder. Keep the shot clear of
        # automatic-pistol ejecta and use the mounted speedloader hand track.
        w.update(viewShellEjectEffect="", worldShellEjectEffect="", adsMoveSpeedScale=.811,
                 hipSpreadFireAdd=1.04, penetrateType="medium", raiseTime=363, firstRaiseTime=494,
                 ammoCounterClip="ShortMagazine", dropAmmoMax=12,
                 reloadSound="weap_m9_reload_npc", reloadEmptySound="weap_m9_reload_npc")
        if info.view == "bw_executioner":
            w.update(weaponClass="spread", shotCount=8, impactType="shotgun",
                     maxRange=info.range_end, maxDist=info.range_end, fightDist=info.range_start+44,
                     adsSpread=4.46, hipSpreadStandMin=5.18, hipSpreadDuckedMin=4.67,
                     hipSpreadProneMin=4.42, hipSpreadMax=9.18, hipSpreadFireAdd=1.52,
                     aimAssistRange=info.range_end-82, aimAssistRangeAds=info.range_end,
                     viewFlashEffect="muzzleflashes/shotgunflash_view", worldFlashEffect="muzzleflashes/shotgunflash")
    if quiet:
        w.update(maxDamageRange=int(info.range_start * 0.78), minDamageRange=int(info.range_end * 0.78))
    if "fmj" in attachments:
        w.update(impactType="shotgun_explode" if w["weaponClass"] == "spread" else "bullet_explode",
                 penetrateMultiplier=1.48, tracerType="fmj_tracer")
    if smg and info.authored:
        # Keep the two shortest receivers clear of the support hand. This
        # only selects the third-person pose. The weapon class stays SMG.
        w["playerAnimType"] = "pistol" if info.view in {"bw_mac11", "bw_pm63"} else "smg"
    if smg:
        w.update(viewShellEjectEffect="shellejects/pistol_view", worldShellEjectEffect="shellejects/pistol",
                 hipSpreadStandMin=2.7, hipSpreadDuckedMin=2.3, hipSpreadProneMin=1.8, hipSpreadMax=6.9,
                 sprintOutTime=204, hipSpreadFireAdd=0.62, sprintInTime=178)
    if gun == "tmp":
        w.update(raiseTime=440, dropTime=330, firstRaiseTime=510, quickRaiseTime=230, quickDropTime=185,
                 lowAmmoWarningThreshold=0.20, penetrateType="small")
    if optic == "thermal":
        # IW4 handles the reticle, the EMP fallback and the temperature pass.
        scope = "scope_overlay_m14_night"
        w.update(thermalScope=1, adsOverlayShader=scope, adsOverlayShaderLowRes=scope + "_low_res",
                 adsOverlayShaderEMP=scope + "_emp", adsOverlayShaderEMPLowRes=scope + "_emp_low_res",
                 adsOverlayReticle="crosshair", adsOverlayWidth=512, adsOverlayHeight=512,
                 adsOverlayWidthSplitscreen=512, adsOverlayHeightSplitscreen=512,
                 adsZoomInFrac=0, adsZoomOutFrac=0, adsZoomFov=17 if gun == "m21" else 21,
                 adsTransInTime=info.ads + 40, adsTransOutTime=info.ads + 18)
    if "heartbeat" in attachments:
        w.update(motionTracker=1)
    kick = info.kick
    if "rof" in attachments:
        w.update(fireTime=round(info.interval * 0.83), hipSpreadFireAdd=0.70)
        kick *= 1.12
    if "grip" in attachments:
        w.update(adsIdleAmount=2.3, adsSwayMaxAngle=1.9)
        kick *= 0.76
    for position in ("ads", "hip"):
        if info.view == "bw_hamr":
            w[position + "GunKickReducedKickBullets"] = 7
            w[position + "GunKickReducedKickPercent"] = 23
        if info.view == "bw_an94":
            # IW4 exposes an initial recoil window, but keeps a fixed cyclic rate.
            w[position + "GunKickReducedKickBullets"] = 2
            w[position + "GunKickReducedKickPercent"] = 46
        for field, magnitude in recoil_envelope(info, w["weaponClass"], position).items():
            factor = kick if "Yaw" in field or "Pitch" in field else 1
            w[position + field] = round(magnitude * factor, 2)
    locations = ["None", "Helmet", "Head", "Neck", "TorsoUpper", "TorsoLower", "Gun"]
    for side in ("Left", "Right"):
        locations.extend(side + part for part in ("ArmUpper", "ArmLower", "Hand", "LegUpper", "LegLower", "Foot"))
    for key in locations:
        w["loc" + key] = 1.4 if key in {"Helmet", "Head"} else 1
    if gun in {"cheytac", "barrett", "wa2000"}:
        w.update(locHelmet=2, locHead=2, locNeck=1.75, locTorsoUpper=1.5,
                 locLeftArmUpper=1.15, locRightArmUpper=1.15)
    for field in w:
        if field.endswith(("Time", "Delay")) and isinstance(w[field], int):
            w[field] /= 1000
    return w


# IW4x has more weapon definitions than the standard client can address
# during a weapon switch. Keep all existing IW4x guns, all extra platforms
# and every independent attachment. A paired mount costs a second weapon
# definition. A standard game reserves IDs for all stock guns and controllers.
PAIR_TABLE = "mp/bw_bling.csv"
STANDARD_LIMIT = 768
STANDARD_PAIRS = {
    # Assault rifles, machine pistols and SMGs
    ("reflex", "silencer"),
    ("reflex", "xmags"),
    ("fmj", "xmags"),
    # Legacy platforms supply more sight and magazine choices
    ("acog", "fmj"),
    ("eotech", "silencer"),
    ("heartbeat", "thermal"),
    ("heartbeat", "silencer"),
    ("rof", "xmags"),
    ("reflex", "rof"),
    ("rof", "thermal"),
    ("grip", "reflex"),
    ("grip", "xmags"),
}


def standard_pair(info, a, b):
    """The menu and game read both orders of the same installed pair."""
    combo = tuple(sorted((a, b)))
    if combo in STANDARD_PAIRS:
        return True
    options = profile_options(info)
    if "reflex" not in options:
        return combo == ("silencer", "xmags") or (combo == ("fmj", "thermal") and "thermal" in options)
    if "xmags" not in options:
        return combo == ("fmj", "reflex")
    return False


def pairing_table(*, extended=False):
    """Only listed pairs may be selected, restored, issued or cached."""
    mode = "expanded" if extended else "standard"
    rows = [f"mode,{mode}"]
    for key, info in sorted(PROFILES.items()):
        for pair in variants(info, extended=extended):
            if len(pair) == 2:
                a, b = pair
                rows.extend((f"{key}_{a}_{b},1", f"{key}_{b}_{a},1"))
    return ("\n".join(rows) + "\n").encode("ascii")


def variants(info: Profile, *, extended=True):
    """Match the server's normalized attachment tokens and preserve stat lookup."""
    options = profile_options(info)
    for n in range(3):
        for selected in combinations(sorted(options), n):
            if sum(a in OPTICS for a in selected) > 1:
                continue
            if n == 2 and not extended and not standard_pair(info, *selected):
                continue
            yield selected


def weapon_name(key, attachments):
    # The first three tokens drive the game's base weapon and attachment
    # queries. The extra suffix gives each variant an independent weapon ID.
    fields = [PROFILES[key].platform, *sorted(attachments), *(["none"] * (2 - len(attachments)))]
    return "_".join([*fields, "bw" + key, "mp"])


def weapon_files(*, compact=False, extended=True, recordings=False, classic=False, handling_game=None,
                 events=False, sound_plan=None):
    if sound_plan is not None and (events or handling_game is None):
        raise ValueError("A full sound plan replaces the event supplement and requires local handling")
    if events and handling_game is None:
        raise ValueError("The transferred action sounds require local weapon handling")
    motions = {}
    if classic:
        if not (compact and recordings and extended):
            raise ValueError("Local hand tracks require the full sound and inventory build")
        import field_bindings

        motions = field_bindings.load(PROFILES)
    handling = None
    if handling_game is not None:
        if not classic:
            raise ValueError("Additional weapon handling requires the classic weapon set")
        import field_handling
        import field_native

        handling = field_handling.load(PROFILES.keys() - motions.keys(), sound_plan)
        if events:
            field_handling.with_events(handling["profiles"])
    files = {}
    for key, info in PROFILES.items():
        for attachments in variants(info, extended=extended):
            weapon = weapon_name(key, attachments)
            path = "weapons/mp/" + weapon
            if len(weapon) > 63 or not re.fullmatch(r"[a-z0-9_]+_mp", weapon) or path in files:
                raise ValueError(f"Bad profile ID {weapon}")
            fields = definition(info, attachments)
            if compact and info.animation in {"ranger", "aa12", "spas12_hb", "benellim4"}:
                from field_feed import install

                install(fields, info)
            if compact and info.animation == "cheytac":
                # Both local motions now seat their magazine at frame 47.
                fields["reloadEmptyAnim"] = "viewmodel_bw_bolt_reload_empty"
            if recordings:
                from field_audio import apply_shot

                apply_shot(fields, key, attachments)
            if key in motions:
                field_bindings.apply(fields, motions[key], attachments)
                if handling is not None:
                    field_handling.align_insert(fields, motions[key])
            elif handling is not None:
                field_handling.apply(fields, handling["profiles"][key], attachments)
            if sound_plan is not None:
                field_handling.first_draw(fields, key)
            if any("\\" in str(value) or "\0" in str(value) for value in fields.values()):
                raise ValueError(f"Invalid raw field for {weapon}")
            text = "WEAPONFILE" + "".join(f"\\{field}\\{value}" for field, value in fields.items())
            files[path] = text.encode("ascii")
    if handling is not None:
        overlays = field_native.files(handling_game, handling["installed"])
        if overlays.keys() & files.keys():
            raise ValueError("A local sound overlay must use an existing IW4x slot")
        files.update(overlays)
    if not extended and len(files) > STANDARD_LIMIT:
        raise ValueError(f"{len(files)} class weapons exceed the tested standard inventory budget")
    return files
