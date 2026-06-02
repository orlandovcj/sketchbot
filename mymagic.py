from daltonapi.api import Atom
from csv import writer
import csv

atom = Atom()

def list_my_magics(name, wallet):
    user_name = str(name).lower()
    user_wallet = str(wallet).lower()
    magic_list = ""
    j=0

    if user_wallet[1:8] in ("mymagic", "/mymagics", "/mymagic"):
        string_wallet=user_wallet[9:25]
        print(string_wallet)
        if len(string_wallet)==0:
            return "Sorry "+ user_name+". Make sure you have entered your Wax wallet correctly with the command /mymagic <wax.wallet>"

        #print("wallet = "+string_wallet +"\n User = "+user_name)
        # Replace the informations "wallet", "collection" and "schema".
        my_magics = atom.get_assets(string_wallet,"brsketchart1","wizardsworld")
        print(my_magics)
        total_magics = len(my_magics)
        points=0
        total_magic_points=0

        if total_magics==0:
            return "Sorry "+ user_name+"\n"+ "I couldn't find assets in " + string_wallet + " wallet. Please, make sure you have entered a valid Wax wallet."

        magic_list = "You have the following assets:" + "\n"

        #print(total_magics)
        #print(my_magics)
        returned_message = ""
        maxpoints = 0
        maxtemplate = ""

        for i in my_magics:
            magic= my_magics[j]
            idasset = magic.get_id()
            template = magic.template.name
            imagem = magic.template.image
            points = MagicPoint(template)
            if points>maxpoints:
                maxpoints=points
                maxtemplate=template

            total_magic_points=total_magic_points+points
            #print(template + "Magic Points = "+ str(points))
            magic_list=magic_list+ magic.name + " ("+str(points)+" Magic Points) \n"
            j=j+1

        #print(magic_list)

        return "Hi "+ user_name+"\n"+ "Your total Magic Points (MP) is "+ str(total_magic_points)+" MP for " + string_wallet + " wallet."+"\n" + magic_list
    

#Atribuição de Magic Points para cada template
def MagicPoint(template):
    nome_template = template
    magicpoints=0

    if nome_template== "Aspiring Wizard":
        magicpoints=15
    elif nome_template=="Apprentice Wizard":
        magicpoints=30
    elif nome_template=="Journeyman Wizard":
        magicpoints=60
    elif nome_template=="Journeywoman Sorceress":
        magicpoints=60
    elif nome_template=="Expert Wizard":
        magicpoints=125
    elif nome_template=="Aspiring Spell Book":
        magicpoints=15
    elif nome_template=="Apprentice Spell Book":
        magicpoints=30
    elif nome_template=="Journeyman Spell Book":
        magicpoints=60
    elif nome_template=="Wooden Magic Wand":
        magicpoints=15
    elif nome_template=="Iron Magic Wand":
        magicpoints=30
    elif nome_template=="Bronze Magic Wand":
        magicpoints=60
    elif nome_template=="Silver Magic Wand":
        magicpoints=125
    elif nome_template=="Golden Magic Wand":
        magicpoints=250
    elif nome_template=="Crystal Magic Wand":
        magicpoints=500
    elif nome_template=="Emerald Magic Wand":
        magicpoints=1000
    elif nome_template=="Blue Magic Potion":
        magicpoints=5
    elif nome_template=="Red Magic Potion":
        magicpoints=5
    elif nome_template=="Yellow Magic Potion":
        magicpoints=5
    elif nome_template=="Basic Magic Key":
        magicpoints=5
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
