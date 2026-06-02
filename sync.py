from daltonapi.api import Atom
from csv import writer
import csv

atom = Atom()

def wax_wallet(name, wallet):
    user_wallet = str(wallet).lower()
    user_name = str(name).lower()

    if user_wallet[1:4] in ("wax", "/wax", "\\wax"):

        # Replace the informations "collection", "schema" and "template_ID".
        sketchers = atom.get_holders("brsketchart1","sketcherclub","654145")
        vips = atom.get_holders("brsketchart1","sketchart22","489958")
        communities = atom.get_holders("brsketchart1","sketcherclub","654189")

        for x in range(0, 50):
            skt = sketchers[x]
            account = skt["account"]
            #print(account)
            string_wallet=wallet[5:20]
            #print(string_wallet)
            if string_wallet == account:
                #print(account)
                file = open('synced.csv','a')
                file.write("Sketcher," + user_name +"," + account+"\n")
                file.close()
#               with open('synced.csv', 'a+', newline='') as write_obj:
#                   csv_writer = writer(write_obj)
#                   csv_writer.write(skt["account"])
                return "Hi "+ user_name+"! " +"\n"+"Your Wax wallet "+ user_wallet[5:20]+ " was successfully whitelisted."

        for y in range(0,30):
            vip = vips[y]
            account = vip["account"]
            #print(account)
            string_wallet=wallet[5:20]
            #print(string_wallet)
            if string_wallet == account:
                #print(account)
                file = open('synced.csv','a')
                file.write("VIP," + user_name +"," + account+"\n")
                file.close()
#               with open('synced.csv', 'a+', newline='') as write_obj:
#               csv_writer = writer(write_obj)
#               csv_writer.writerow(vip.values())
                return "Hi "+ user_name+"! " +"\n"+"Your Wax wallet "+ user_wallet[5:20]+ " was successfully whitelisted."

        for z in range(0,45):
            community = communities[z]
            account = community["account"]
            #print(account)
            string_wallet=wallet[5:20]
            #print(string_wallet)
            if string_wallet == account:
                #print(account)
                file = open('synced.csv','a')
                file.write("Community," + user_name +"," + account+"\n")
                file.close()
#               with open('synced.csv', 'a+', newline='') as write_obj:
#               csv_writer = writer(write_obj)
#               csv_writer.writerow(vip.values())
                return "Hi "+ user_name+"! " +"\n"+"Your Wax wallet "+ user_wallet[5:20]+ " was successfully whitelisted."

        print("Error")
        return "Sorry "+ user_name+"\n"+ "I couldn't find your Wax wallet. If you are a pass holder, make sure you have entered your Wax wallet correctly."
    
