import os
import json
from sklearn.neighbors import KernelDensity
import numpy as np

root = "/home/danny/decomps/pokeyellow"

fpath_pkmn_data_json = os.path.join(root, "_DAN/pkmn_data.json")
with open(fpath_pkmn_data_json, "r", encoding="utf-8") as f:
    pkmn_data = json.load(f)

fpath_move_data_json = os.path.join(root, "_DAN/move_data.json")
with open(fpath_move_data_json, "r", encoding="utf-8") as f:
    move_data = json.load(f)

############################
# Building the pokedex
############################

pkmn_stat_info = {key: {"all": [], "max": 0, "min": 256} for key in ["HP", "Atk", "Def", "Spd", "Spc", "BST"]}

N = 150
sample_x = [x * 250 / N for x in range(0, N + 1)]
MAX_MAX_Y = 0
for stat in pkmn_stat_info.keys():
    if stat == "BST":
        MAX_STAT = 590
        BANDWIDTH = 10
    else:
        MAX_STAT = 180
        BANDWIDTH = 7
    sample_x = [x * MAX_STAT / N for x in range(0, N + 1)]
    for pkmn in pkmn_data.keys():
        this_stat = int(pkmn_data[pkmn]["Stats"][stat])
        pkmn_stat_info[stat]["all"].append(this_stat)
        pkmn_stat_info[stat]["max"] = max(pkmn_stat_info[stat]["max"], this_stat)
        pkmn_stat_info[stat]["min"] = min(pkmn_stat_info[stat]["min"], this_stat)
    kde_array = np.array([[x] for x in pkmn_stat_info[stat]['all']])
    kde = KernelDensity(kernel='gaussian', bandwidth=BANDWIDTH).fit(kde_array)
    pdf_y = np.exp(kde.score_samples([[x] for x in sample_x]))
    MAX_MAX_Y = max(max(pdf_y), MAX_MAX_Y)
    pdf_x = [round(x / MAX_STAT, 5) for x in sample_x]
    pkmn_stat_info[stat]["pdf"] = [[x, y] for x, y in zip(pdf_x, pdf_y)]

y_shift = 0.025
for stat in pkmn_stat_info.keys():
    file_name = f"pdf_{stat}.table"
    if os.path.exists(file_name):
        os.remove(file_name)
    data_list = [(0, 0)]
    if stat == "BST":
        divisor = 1.1 * max([y for _, y in pkmn_stat_info[stat]["pdf"]])
    else:
        divisor = MAX_MAX_Y
    for this_x, this_y_raw in pkmn_stat_info[stat]["pdf"]:
        this_y = this_y_raw / divisor
        this_y = this_y if this_y >= 0.001 else 0
        this_y = round((1 - y_shift) * 0.95 * this_y, 5) + y_shift
        data_list.append((this_x, this_y))
    data_list.append((1, 0))
    with open(file_name, 'w', encoding="utf-8") as f:
        f.write('\n'.join([f"{x} {y}" for x, y in data_list]))

### Compiling data for the pokedex entries

default_location_colors = {}
for pkmn in pkmn_data.keys():
    for loc in pkmn_data[pkmn]["Map Color Data"].keys():
        if not loc in default_location_colors.keys():
            default_location_colors[loc] = "White"

def create_learnset_string(level, type, name):
    return f"{level}/{type.lower()}/{name.lower()}"
def create_color_command(loc, color):
    return f"\\colorlet{{color{loc}}}{{{color}}}"

pokedex_entry_data = {}
for pkmn, this_data in pkmn_data.items():
    pokedex_entry_data[pkmn] = {
        "NUM": this_data["Pokedex Number"],
        "Name": this_data["Name"].replace("♀", " (F)").replace("♂", " (M)").replace("MR.MIME", "MR. MIME"),
        "Types": this_data["Types"],
        "DEX": this_data["Pokedex"],
    }
    learnset_strings = []
    for move in this_data["Starting Moves"]:
        learnset_strings.append(create_learnset_string("--", move_data[move]['Type'], move_data[move]['Name']))
    for level, move in this_data["Level-Up Moves"]:
        learnset_strings.append(create_learnset_string(level, move_data[move]['Type'], move_data[move]['Name']))
    if len(learnset_strings) > 0:
        pokedex_entry_data[pkmn]["Learnset Image"] = "{" + ", ".join(learnset_strings) + "}"
        pokedex_entry_data[pkmn]["Total Moves"] = len(learnset_strings)
    else:
        pokedex_entry_data[pkmn]["Learnset Image"] = None
        pokedex_entry_data[pkmn]["Total Moves"] = 0
        print(f"[LEARNS NO MOVES] {pkmn}")
    pokedex_entry_data[pkmn]["Sprite Command"] = "\\includegraphics{SPRITE" + str(this_data["Pokedex Number"]) + ".png}"
    pokedex_entry_data[pkmn]["Art Command"] = "\\includegraphics[height=0.25\\linewidth]{ART" + str(this_data["Pokedex Number"]) + ".png}"
    this_pkmn_stats = [this_data["Stats"]["HP"], this_data["Stats"]["Atk"], this_data["Stats"]["Def"], this_data["Stats"]["Spd"], this_data["Stats"]["Spc"], this_data["Stats"]["BST"]]
    this_pkmn_stat_strings = [str(s) for s in this_pkmn_stats]
    pokedex_entry_data[pkmn]["Stat Image"] = "\\statimage{" + '}{'.join(this_pkmn_stat_strings) + "}"
    if this_data["Pre-evolution"] is not None:
        pre_evo_data = this_data["Pre-evolution"]
        evo_method = pre_evo_data[0]
        evo_param = pre_evo_data[1]
        evo_pkmn = pre_evo_data[2]
        if evo_method == "LEVEL":
            method_string = f"at level {evo_param}"
        elif evo_method == "STONE":
            method_string = evo_param.replace("_", " ").lower()
        else:
            print(f"[INVALID EVOLUTION] {pkmn}")
        name_string = pkmn_data[evo_pkmn]["Name"].title()
        pokedex_number = pkmn_data[evo_pkmn]["Pokedex Number"]
        pokedex_entry_data[pkmn]["Evo Command"] = f"\\mapevolines{{{name_string}}}{{{method_string}}}{{{pokedex_number}}}"
    else:
        pokedex_entry_data[pkmn]["Evo Command"] = ""
    this_location_colors = {}
    key_data = set()
    found_colors = set()
    for loc, color_data in this_data["Map Color Data"].items():
        color = color_data[0]
        text = color_data[1]
        this_location_colors[loc] = color
        if color != "White" and not color in found_colors:
            key_data.add(f"{color}/{text}")
            found_colors.add(color)
    all_map_colors = "{" + ', '.join([f"color{loc}/{color}" for loc, color in this_location_colors.items()]) + "}"
    all_key_colors = "{" + ', '.join(list(key_data)) + "}"
    pokedex_entry_data[pkmn]["Map Data"] = f"\\mapwithevo{{{all_key_colors}}}{{{all_map_colors}}}{{{pokedex_entry_data[pkmn]['Evo Command']}}}"

pokedex_entry_data_sorted = dict(sorted(pokedex_entry_data.items(), key=lambda item: item[1]["NUM"]))

list_of_latex_lines = []
for pkmn, this_data in pokedex_entry_data_sorted.items():
    list_of_args = [
        this_data['Name'].title(),
        this_data['Types'][0].lower(),
        this_data['Types'][1].lower(),
        str(this_data['NUM']),
        this_data['Learnset Image'],
        this_data['Stat Image'],
        this_data['Map Data'],
        this_data['DEX'],
    ]
    list_of_latex_lines.append("\\pkmncard{" + "}{".join(list_of_args) + "}")
    list_of_latex_lines.append("")
    
fpath_pkmn_data_json = os.path.join(root, "_DAN/latex_content_pokedex.tex")
if os.path.exists(fpath_pkmn_data_json):
    os.remove(fpath_pkmn_data_json)
with open(fpath_pkmn_data_json, 'w', encoding="utf-8") as f:
    f.write("\n".join(list_of_latex_lines))

############################
# Building the moves
############################

    # "POUND": {
    #     "Effect": "No additional effect.",
    #     "Power": 40,
    #     "Type": "NORMAL",
    #     "Accuracy": 100,
    #     "PP": 35,
    #     "Name": "POUND"
    # },

PHYSICAL_TYPES = [s.lower() for s in ["NORMAL", "GROUND", "ROCK", "FIGHTING", "DRAGON", "FLYING", "BUG", "POISON"]]
SPECIAL_TYPES = [s.lower() for s in ["PSYCHIC", "GHOST", "FIRE", "WATER", "GRASS", "ELECTRIC", "ICE"]]
type_order_dict = {}
counter = 1
for t in PHYSICAL_TYPES + SPECIAL_TYPES:
    type_order_dict[t] = counter
    counter += 1

for move_key in move_data.keys():
    effect = move_data[move_key]["Effect"]
    power = move_data[move_key]["Power"]
    power_str = str(power)
    move_data[move_key]["Sort Var"] = power
    type = move_data[move_key]["Type"].lower()
    accuracy = move_data[move_key]["Accuracy"]
    pp = move_data[move_key]["PP"]
    name = move_data[move_key]["Name"].lower()
    move_data[move_key]["Is Status"] = power < 1
    move_data[move_key]["Is Phys"] = power > 0 and type in PHYSICAL_TYPES
    move_data[move_key]["Is Spec"] = power > 0 and type in SPECIAL_TYPES
    if move_data[move_key]["Is Status"]:
        power_str = "--"
    if effect == "Guaranteed to hit.":
        accuracy = "$\\infty$"
    if power == 1:
        power_str = "--"
    if effect == "Causes the target to faint.":
        power_str = "$\\infty$"
        move_data[move_key]["Sort Var"] = 99999
    move_data[move_key]["latex"] = f"{name}/{type}/{power_str}/{accuracy}/{pp}/{effect}"
    
move_data_sorted = dict(sorted(move_data.items(), key=lambda item: (item[1]["Sort Var"], item[0])))

n_rows = 42
counter = 1
lists = []
this_chunk=[]
for _, this_move_data in move_data_sorted.items():
    this_chunk.append(this_move_data["latex"])
    if counter % n_rows == 0 or counter == len(move_data_sorted):
        lists.append(this_chunk)
        this_chunk = []
    counter += 1

# print(lists)

# print("{" + ", ".join(lists[1]) + "}")

all_latex_lists = []
for chunk in lists:
    all_latex_lists.append(f"\\singlemovechart{{{len(chunk)}}}{{{{" + ", ".join(chunk) + "}}")
move_chart_latex_command = "\\allmovecharts{{" + ", ".join(all_latex_lists) + "}}"

fpath_move_chart_json = os.path.join(root, "_DAN/latex_content_moves.tex")
if os.path.exists(fpath_move_chart_json):
    os.remove(fpath_move_chart_json)
with open(fpath_move_chart_json, 'w', encoding="utf-8") as f:
    f.write(move_chart_latex_command)