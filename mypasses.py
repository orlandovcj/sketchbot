import db
from daltonapi.api import Atom
from csv import writer
import csv
import mysql.connector

atom = Atom()

def list_my_passes(name, wallet):
    user_name = str(name).lower()
    user_wallet = str(wallet).lower()
    passes_list = ""
    j=0

    #conecta com o banco de dados MySQL
    connection = db.get_connection()

    cursor = connection.cursor()

    sql = "SELECT * FROM whitelist WHERE username='"+user_name+"'"
    cursor.execute(sql)
    results = cursor.fetchall()

    # Fecha conexão com banco de dados
    cursor.close()
    connection.close()

    if len(results)>0:
        # Localiza o registro do usuário
        row = results[0]
        db_id, db_username, db_wallet, db_passholder, db_skart, db_claimed, next_token_claim = row

        # Replace the informations "wallet", "collection" and "schema".
        my_passes = atom.get_assets(db_wallet,"brsketchart1","sketcherclub")
        total_passes = len(my_passes)
        if total_passes==0:
            return "Sorry "+ user_name+"\n"+ "I couldn't find passes in your Wax wallet. If you are a pass holder, make sure you have entered your Wax wallet correctly."

        passes_list = "The wallet <b>"+ db_wallet + "</b> has the following passe(s):" + "\n"
        returned_message = ""

        for i in my_passes:
            passe= my_passes[j]
            passes_list=passes_list+ passe.name +"\n"
            template = passe.template
            j=j+1

        return "Hi "+ user_name+"\n"+ passes_list

    else:
        return "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax <i>wallet.wam</i></b> command (replace <i>wallet.wam</i> with your wax wallet)."

