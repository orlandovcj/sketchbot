import db
import mysql.connector
import datetime
from daltonapi.api import Atom
from csv import writer
import csv

atom = Atom()

def list_templates(name, wallet):
    user_wallet = str(wallet[5:20]).lower()
    user_name = str(name).lower()

    # Replace the informations "wallet", "collection" and "schema".
    my_templates = atom.get_collection("brsketchart1")
    #total_templates = len(my_templates)
    print(my_templates)

    #conecta com o banco de dados MySQL
    connection = db.get_connection()

    cursor = connection.cursor()

    sql = "SELECT * FROM templates"
    cursor.execute(sql)
    results = cursor.fetchall()



    # Fecha conexão com banco de dados
    cursor.close()
    connection.close()

    print("FIM")
    return "Hi "+user_name+" ! Templates list has been successfully generated!"

'''
        if len(results)>0:
            # Localiza o registro do usuário
            sql = "SELECT * FROM duckhunt WHERE username='"+user_name+"'"
            cursor.execute(sql)
            results = cursor.fetchall()
            row = results[0]
            #print(row)
            #print(points)
            db_id, db_username, db_wallet, db_points, db_bullets, db_level = row

            sql = "UPDATE duckhunt SET username = %s, wallet = %s, points = %s, bullets = %s, level = %s WHERE id = %s"
            data = (db_username,user_wallet, db_points, db_bullets, db_level, db_id)

            cursor.execute(sql, data)
            connection.commit()
            recordsaffected = cursor.rowcount

            # Fecha conexão com banco de dados
            cursor.close()
            connection.close()

            return "Hi "+user_name+" ! Your wax wallet "+user_wallet+" has been successfully updated!"

        else:
            sql = "INSERT INTO duckhunt (username, wallet, points, bullets, level) VALUES (%s, %s, %s, %s, %s)"
            data = (user_name, user_wallet, 0, 6, 1)
            cursor.execute(sql, data)
            connection.commit()
            cursor.close()
            connection.close()
            return "Hi "+user_name+" ! Your wax wallet "+user_wallet+" has been successfully whitelisted!"

'''
