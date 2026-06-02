from daltonapi.api import Atom
from csv import writer
import csv

atom = Atom()

def list_my_assets(name, wallet):
    user_name = str(name).lower()
    user_wallet = str(wallet).lower()
    assets_list = ""
    j=0

    if user_wallet[1:9] in ("myassets", "/myassets", "/myasset"):

        string_wallet=wallet[10:25]
        #print(string_wallet)
        # Replace the informations "wallet", "collection" and "schema".
        my_assets = atom.get_assets(string_wallet,"brsketchart1","sketchart23")
        total_assets = len(my_assets)
        points=0
        total_magic_points=0

        if total_assets==0:
            return "Sorry "+ user_name+"\n"+ "I couldn't find assets in " + string_wallet + " wallet. Please, make sure you have entered a valid Wax wallet."

        assets_list = "You have the following assets:" + "\n"

        #print(total_assets)
        #print(my_assets)
        returned_message = ""

        for i in my_assets:
            asset= my_assets[j]
            template = asset.template.name
            points = MagicPoint(template)
            total_magic_points=total_magic_points+points
            #print(template + "Magic Points = "+ str(points))
            assets_list=assets_list+ asset.name + "\n"
            j=j+1

        #print(assets_list)

        return "Hi "+ user_name+"\n"+ assets_list
    

#Atribuição de Magic Points para cada template
def MagicPoint(template):
    nome_template = template
    magicpoints=0

    if nome_template== "Aspiring Wizard":
        magicpoints=15
    elif nome_template=="Apprentice Wizard":
        magicpoints=30
    elif nome_template=="Aspiring Spell Book":
        magicpoints=15
    elif nome_template=="Apprentice Spell Book":
        magicpoints=30
    elif nome_template=="Wooden Magic Wand":
        magicpoints=15
    elif nome_template=="Iron Magic Wand":
        magicpoints=30
    else:
        magicpoints=0

    return magicpoints

# Implementação de um Switch-Case (isso é apenas um exemplo não está em uso nesta app)
def SwitchTemplate(argument):
    switcher = {
        0: " This is Case Zero ",
        1: " This is Case One ",
        2: " This is Case Two ",
    }
    return switcher.get(argument, "nothing")
