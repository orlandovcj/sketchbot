import httpx

httpx_client = httpx.AsyncClient(timeout=30.0)
import db
import mysql.connector
from datetime import datetime, timedelta
import time
import pyntelope
#from pyntelope import Client, Transaction, Action, Authorization
from csv import writer
from daltonapi.api import Atom
from waxNFTdispatcher import AssetSender
import constants, csv, random, constants, os, requests

atom = Atom()

start = datetime.now()
game_duration = 15
game_pause = 1
isgameover=False
skart_silver = "815019"
skart_gold = "815022"
love_gold = "816146"
bag_of_love = "819348"
template_VIP = "865263"
user_vip="N"
template_Community = "901910"
template_SmellyClan = "745184"
template_ExoticKittyz = "782633"
template_DoctorDoom = "792035"
template_DUST_Janice = "806694"  # https://atomichub.io/explorer/template/wax-mainnet/dust/Sugar-Queen-Janice_806694
template_Quest_Master = "817414" # https://atomichub.io/explorer/template/wax-mainnet/dust/817414
template_Underground = "826363"  # https://atomichub.io/explorer/template/wax-mainnet/dust/826363
#template_Underground = "790896"  # apenas para teste
wuf_reward_value = 3000
dust_reward_value = 0
quest_reward_value = 0
underground_reward_value = 0
# URL do Ollama (assumindo que ele está rodando localmente na porta padrão)
OLLAMA_URL = "http://localhost:11434/api/generate"
API_BASE_URL = "https://atomic.hivebp.io"

# Conectando ao endpoint do Hyperion (por padrão para WAX)
#client = Client("https://api.wax.liquidstudios.io")
#client = HyperionClient("https://wax.eosusa.io")


# Returns a list of all holders of a template.
async def get_holders(collection_name, schema_name, template_id):
    holders = set()
    page = 1
    limit = 100

    while True:
        url = (
            f"{API_BASE_URL}/atomicassets/v1/assets?"
            #f"https://wax.eosusa.io/atomicassets/v1/assets?"
            f"collection_name={collection_name}"
            f"&schema_name={schema_name}"
            f"&template_id={template_id}"
            f"&page={page}"
            f"&limit={limit}"
        )
        response = await httpx_client.get(url)
        if response.status_code != 200:
            print(f"Erro na requisição: {response.status_code}")
            break

        data = response.json().get("data", [])

        if not data:
            break

        # Adiciona os owners únicos
        for asset in data:
            owner = asset.get("owner")
            if owner:
                holders.add(owner)

        # Se menos que o limite, acabou
        if len(data) < limit:
            break

        page += 1

    return list(holders)


# Returns a list of all asset IDs for a given template in a wax wallet.
async def get_assets(owner, collection_name, schema_name, template_id):
    assets = []
    page = 1
    limit = 100

    while True:
        url = (
            f"{API_BASE_URL}/atomicassets/v1/assets?"
            #f"https://wax.eosusa.io/atomicassets/v1/assets?"
            f"owner={owner}"
            f"&collection_name={collection_name}"
            f"&schema_name={schema_name}"
            f"&template_id={template_id}"
            f"&page={page}&limit={limit}"
        )

        response = await httpx_client.get(url)
        if response.status_code != 200:
            print(f"Erro na requisição: {response.status_code}")
            break

        data = response.json().get("data", [])
        if not data:
            break

        assets.extend(data)

        if len(data) < limit:
            break

        page += 1

    return assets

# Returns the image (IPFS address) of a given asset ID.
async def get_asset_image(asset_id, as_url=True):
    url = f"{API_BASE_URL}/atomicassets/v1/assets/{asset_id}"
    #url = f"https://wax.eosusa.io/atomicassets/v1/assets/{asset_id}"

    try:
        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json().get("data", {})

        # Tenta buscar na estrutura mais comum
        image_hash = (
            data.get("data", {}).get("img") or
            data.get("immutable_data", {}).get("img") or
            data.get("template", {}).get("immutable_data", {}).get("img")
        )

        if not image_hash:
            return ""

        return f"https://ipfs.io/ipfs/{image_hash}" if as_url else image_hash

    except Exception as e:
        print(f"Erro ao buscar imagem do asset {asset_id}: {e}")
        return ""

# Returns the collection name of a given asset ID.
async def get_asset_collection(asset_id):
    url = f"{API_BASE_URL}/atomicassets/v1/assets/{asset_id}"
    #url = f"https://wax.eosusa.io/atomicassets/v1/assets/{asset_id}"


    try:
        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json().get("data", {})

        # Acessa o nome da coleção
        collection_name = data.get("collection", {}).get("collection_name")

        return collection_name

    except Exception as e:
        print(f"Erro ao buscar coleção do asset {asset_id}: {e}")
        return None

# Returns the image (IPFS address) of a given collecion and template ID.
async def get_template_image(collection_name, template_id, as_url=True):
    url = f"{API_BASE_URL}/atomicassets/v1/templates/{collection_name}/{template_id}"
    #url = f"https://wax.eosusa.io/atomicassets/v1/templates/{collection_name}/{template_id}"

    try:
        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json().get("data", {})

        # Busca o hash da imagem no campo immutable_data
        image_hash = (
            data.get("immutable_data", {}).get("img") or
            data.get("data", {}).get("img")
        )

        if not image_hash:
            return ""

        return f"https://ipfs.io/ipfs/{image_hash}" if as_url else image_hash

    except Exception as e:
        print(f"Erro ao buscar imagem do template {template_id}: {e}")
        return ""

# Bate papo com o Guru
async def askguru(text):
    question = "Please, answer in a single paragraph long "+text
    # Configuração do payload para a API do Ollama
    # "model": "deepseek-r1:1.5b" é o modelo mais básico do DeepSeek.
    # "model": "tinyllama:latest" é mais rápido porque não apresenta detalhes do processo "mental" da IA.
    # "model" : "llama3.2:1b" parece ser melhor. É mantido pela Meta
    payload = {
        "model": "tinyllama:latest",    # Modelo que você está usando.
        "prompt": question,                 # A pergunta do usuário
        "stream": False                 # Para receber a resposta de uma vez
    }

    # Enviar a requisição POST para o Ollama
    response = await httpx_client.post(OLLAMA_URL, json=payload)

    # Verificar se a requisição foi bem-sucedida
    if response.status_code == 200:
        # Extrair a resposta do JSON retornado
        resposta = response.json().get("response", "Não foi possível obter uma resposta.")
        return resposta
    else:
        return f"Erro ao conectar ao Ollama: {response.status_code}"


# Inclui ou atualiza a wax wallet do player na base de dados
async def mywax(user_id, name, datatable, wallet):
    user_data=[]
    user_id_telegram=str(user_id).lower()
    user_name = str(name).lower()
    if wallet=="/wax" or wallet=="/wax@mr_sketchbot":
        return "Hi "+user_name+" ! You can register your wax wallet with <b>/wax <i>wallet.wam</i></b> command (replace <i>wallet.wam</i> with your wax wallet)."
    else:
        command, user_wallet = wallet.split()

    if command in ("wax", "/wax", "\\wax"):

        if (len(user_wallet)==0) or user_wallet=="mr_sketchbot":
            return "Hi "+user_name+" ! You can register your wax wallet with <b>/wax <i>wallet.wam</i></b> command (replace <i>wallet.wam</i> with your wax wallet)."

        user_data = await getData(user_name, datatable, user_wallet)

        # Replace the informations "wallet", "collection" and "schema".
        #my_VIP = await get_assets(user_wallet,"brsketchart1","sketcherclub",template_VIP)
        my_Community = await get_assets(user_wallet,"brsketchart1","sketcherclub",template_Community)
        my_SmellyClan = await get_assets(user_wallet,"justjanicejm","sugarqueeny",template_SmellyClan)
        my_ExoticKitties = await get_assets(user_wallet,"exotickittyz","membership",template_ExoticKittyz)
        my_DoctorDoom = await get_assets(user_wallet,"doomsworksv1","hammers",template_DoctorDoom)
        total_passes = len(my_Community)+len(my_SmellyClan)+len(my_ExoticKitties)+len(my_DoctorDoom)

        user_vip="N"

        if total_passes==0:
            ispassholder="N"
        else:
            ispassholder="Y"

        user_data[3]=ispassholder
        user_data[9]=user_vip
        user_data[10]=user_id_telegram

        updateMessage = await updateData(user_data, datatable)

        return updateMessage

# Atualiza a tabela de pass holders e gera arquivo CSV
async def passholders(name, wallet):
    user_wallet = str(wallet).lower()
    user_name = str(name).lower()

    # Abre conexão com o banco de dados
    connection = await db.get_pool().acquire()
    cursor = await connection.cursor()

    # Deleta todos os nomes da tabela para receber a atualização
    sql = "DELETE FROM passholders WHERE assets > 0"
    await cursor.execute(sql)

   # Replace the informations "collection", "schema" and "template_ID".
    communities = await get_holders("brsketchart1","sketcherclub",template_Community)
    smellyClan = await get_holders("justjanicejm","sugarqueeny",template_SmellyClan)
    exoticKitties = await get_holders("exotickittyz","membership",template_ExoticKittyz)
    doctorDoomHolders = await get_holders("doomsworksv1","hammers",template_DoctorDoom)
    total_Smelly = len(smellyClan)
    total_community = len(communities)
    total_exoticKittyz = len(exoticKitties)
    total_DoctorDoomHolders = len(doctorDoomHolders)

    for z in range(0, total_community):
        account = communities[z]
        sql = "INSERT INTO passholders (type, wax_wallet, assets) VALUES (%s, %s, %s)"
        data = ("Community", account, 1)
        await cursor.execute(sql, data)
        await connection.commit()

    for x in range(0, total_exoticKittyz):
        account = exoticKitties[x]
        sql = "INSERT INTO passholders (type, wax_wallet, assets) VALUES (%s, %s, %s)"
        data = ("Exotic", account, 1)
        await cursor.execute(sql, data)
        await connection.commit()

    for s in range(0, total_Smelly):
        account = smellyClan[s]
        sql = "INSERT INTO passholders (type, wax_wallet, assets) VALUES (%s, %s, %s)"
        data = ("Smelly", account, 1)
        await cursor.execute(sql, data)
        await connection.commit()

    for t in range(0, total_DoctorDoomHolders):
        account = doctorDoomHolders[t]
        sql = "INSERT INTO passholders (type, wax_wallet, assets) VALUES (%s, %s, %s)"
        data = ("DoctorDoom", account, 1)
        await cursor.execute(sql, data)
        await connection.commit()

    await cursor.close()
    db.get_pool().release(connection)
    return "Hi "+ user_name+"\n"+ "The Pass Holders list was generated."

# Verifica se o usuário possui um DUST Enhancer da coleção da Janice
async def locate_DUST_Enhancer(wallet):
    try:
        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner={wallet}&collection_name=dust&template_id={template_DUST_Janice}&limit=1"
        #url = f"https://wax.eosusa.io/atomicassets/v1/assets?owner={wallet}&collection_name=dust&template_id={template_DUST_Janice}&limit=1"

        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json()

        my_DUST = len(data["data"])
        if my_DUST>= 1:
            dust_reward_value = 25 * my_DUST
        else:
            dust_reward_value = 0

        return dust_reward_value

    except Exception as e:
        print(f"Erro: {e}")
        return "DUST enhancer not found."

# Verifica se o usuário possui um Quest Master DUST Enhancer (este enhancer vai pagar 25 DUST durante 6 meses)
async def locate_Quest_Master(wallet):
    try:

        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner={wallet}&collection_name=dust&template_id={template_Quest_Master}&limit=1"
        #url = f"https://wax.eosusa.io/atomicassets/v1/assets?owner={wallet}&collection_name=dust&template_id={template_Quest_Master}&limit=1"

        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json()

        my_Quest_Master = len(data["data"])
        if (my_Quest_Master)>= 1:
            quest_reward_value = 25 * my_Quest_Master
        else:
            quest_reward_value = 0

        return quest_reward_value

    except Exception as e:
        print(f"Error: {e}")
        return "Quest Master DUST enhancer not found."


# Verifica se o usuário possui um Underground DUST Enhancer (este enhancer vai pagar 25 DUST durante 6 meses)
async def locate_Underground(wallet):
    try:

        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner={wallet}&collection_name=dust&template_id={template_Underground}&limit=1"
        #url = f"https://wax.eosusa.io/atomicassets/v1/assets?owner={wallet}&collection_name=dust&template_id={template_Underground}&limit=1"

        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json()

        my_Underground = len(data["data"])
        if (my_Underground)>= 1:
            underground_reward_value = 25 * (my_Underground)
        else:
            underground_reward_value = 0

        #print("Undergroud Reward value",underground_reward_value)

        return underground_reward_value

    except Exception as e:
        print(f"Error: {e}")
        return "Underground DUST enhancer not found."



# Verifica se o usuário possui um VIP Pass
async def locate_VIP_Pass(wallet):
    try:

        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={template_VIP}&limit=1"
        #url = f"https://wax.eosusa.io/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={template_VIP}&limit=1"

        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json()

        my_VIP = len(data["data"])
        if (my_VIP)>= 1:
            is_VIP = True
        else:
            is_VIP = False

        return is_VIP

    except Exception as e:
        print(f"Error: {e}")
        return "VIP Pass not found."




# Verifica se o usuário possui um Community Pass
async def locate_Community_Pass(wallet):
    try:

        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={template_Community}&limit=1"
        #url = f"https://wax.eosusa.io/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={template_Community}&limit=1"

        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json()

        my_Community = len(data["data"])
        if (my_Community)>= 1:
            is_Community = True
        else:
            is_Community = False
        print("IS COMMUNITY PASS HOLDER")
        return is_Community

    except Exception as e:
        print(f"Erro: {e}")
        return "Community Pass not found."


# Envia um NFT para uma Wax wallet
async def send_NFT(name, text):
    usar_data = []
    user_name = str(name).lower()
    datatable="whitelist"

    if text=="/send" or text=="/send@mr_sketchbot":
        return "Hi "+user_name+"\n<i>Enter the username to whom you want to send an NFT as a gift.</i> \nYou can send a NFT with the <b>/send</b> <i>@username</i> command."
    else:
        command, dest_user = text.split()
        dest_user = dest_user.lower()

    if user_name== "@orlandovcj" or user_name=="@alesscastro":
        # Sketch Art Collection
        #private_key = constants.PRIVATE_KEY_ESABG
        #collection = "brsketchart1"
        #collection_wallet = "brsketchart1"
        #schema_NFT = "promo.stuff"
        #template_NFT = "679189"

        # Robopainter Collection
        private_key = constants.PRIVATE_KEY_ALLCOLORS
        collection = "robotpainter"
        collection_wallet = "allcolors.gm"
        #schema_NFT = "robopainting"
        #template_NFT = "759065"
        gift2send = []
        gift2send.append(("robopainting", "759065"))
        image_Gift = "https://atomichub-ipfs.com/ipfs/QmQZtyYdzPhHCRMb8XisvUENCDt8UUHaKkzneFn7u9UyyQ"
        # url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=brsketchart1&owner=brsketchart1&page=1&limit=500&order=desc&sort=asset_id"
        #url = "https://wax.eosusa.io/atomicassets/v1/assets?collection_name=brsketchart1&owner=brsketchart1&page=1&limit=500&order=desc&sort=asset_id"
        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner=allcolors.gm&page=1&limit=500&order=desc&sort=asset_id"
        #url = "https://wax.eosusa.io/atomicassets/v1/assets?owner=allcolors.gm&page=1&limit=500&order=desc&sort=asset_id"
        #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?owner=allcolors.gm&page=1&limit=500&order=desc&sort=asset_id"

        try:
            response = requests.head(image_NFT, timeout=5)
            # Se o status não for 200 (OK), usamos a imagem local
            if response.status_code != 200:
                image_NFT = "generic_NFT.png"
        except Exception:
            # Caso ocorra erro de conexão, timeout ou DNS
            image_NFT = "generic_NFT.png"

    elif user_name=="@fingers25":
        # AfricanEmpire Collection
        private_key = constants.PRIVATE_KEY_AFRICANEMP1R
        collection = "kingandqueen"
        collection_wallet = "africanemp1r"
        #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=kingandqueen&owner=africanemp1r&page=1&limit=500&order=desc&sort=asset_id"
        #url = "https://wax.eosusa.io/atomicassets/v1/assets?collection_name=kingandqueen&owner=africanemp1r&page=1&limit=500&order=desc&sort=asset_id"
        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner=africanemp1r&page=1&limit=500&order=desc&sort=asset_id"
        #url = "https://wax.eosusa.io/atomicassets/v1/assets?owner=africanemp1r&page=1&limit=500&order=desc&sort=asset_id"
        #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?owner=africanemp1r&page=1&limit=500&order=desc&sort=asset_id"

    elif user_name=="@justjanice1968":
        # JustJanice Collection
        private_key = constants.PRIVATE_KEY_SUGARQUEENJ2
        collection = "justjanicejm"
        collection_wallet = "sugarqueenj2"
        #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=justjanicejm&owner=sugarqueenj2&page=1&limit=500&order=desc&sort=asset_id"
        #url = "https://wax.eosusa.io/atomicassets/v1/assets?collection_name=justjanicejm&owner=sugarqueenj2&page=1&limit=500&order=desc&sort=asset_id"
        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=500&order=desc&sort=asset_id"
        #url = "https://wax.eosusa.io/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=500&order=desc&sort=asset_id"


    elif user_name=="@martin_brander":
        # ByJurassic Collection
        private_key = constants.PRIVATE_KEY_BYJURASSIC23
        collection = "byjurassicfx"
        collection_wallet = "byjurassic23"
        #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=byjurassicfx&owner=byjurassic23&page=1&limit=500&order=desc&sort=asset_id"
        url = f"{API_BASE_URL}/atomicassets/v1/assets?collection_name=byjurassicfx&owner=byjurassic23&page=1&limit=500&order=desc&sort=asset_id"
        #url = "https://wax.eosusa.io/atomicassets/v1/assets?collection_name=byjurassicfx&owner=byjurassic23&page=1&limit=500&order=desc&sort=asset_id"

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        collection = asset['collection']['collection_name']
        schema_name = asset['schema']['schema_name']
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])

    try:
        image_asset = await get_asset_image(list_assets[0])
    except Exception as e:
        image_asset=""
        print(f"Template image error: {e}")

    # Create object
    # Se quiser enviar um template específico descomentar as linhas abaixo
    '''
    if user_name== "@orlandovcj" or user_name=="@alesscastro":
        assetsender = AssetSender("robotpainter", "allcolors.gm", constants.PRIVATE_KEY_ALLCOLORS)
    else:
        assetsender = AssetSender(collection, collection_wallet, private_key)
    '''

    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user,datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]

        # Send assets with given asset ID to the given wallet
        if user_name== "@orlandovcj" or user_name=="@alesscastro":
            # Se quiser enviar um template específico descomentar as linhas abaixo:
            '''
            print("enviando gift: ", gift2send)
            send_transaction = assetsender.send_or_mint_assets(gift2send, user_wallet)
            print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[0][1]))
            registro = user_name+" just sent a special gift to "+user_username+"'s wallet.\n"+"Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[0][1])+"\n"+image_Gift
            '''
            print("enviando asset ID: ", asset2send)
            #assetsender.send_assets((asset2send), user_wallet)
            send_transaction = assetsender.send_assets((asset2send), user_wallet)
            print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
            if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                registro = user_name+" the transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
            else:
                registro = user_name+" just sent a special gift to "+user_username+"'s wallet.\n"+image_asset+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:
            print("enviando asset ID: ", asset2send)
            #assetsender.send_assets((asset2send), user_wallet)
            send_transaction = assetsender.send_assets((asset2send), user_wallet)
            print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
            if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                registro = user_name+" the transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
            else:
                registro = user_name+" just sent a special gift to "+user_username+"'s wallet.\n"+image_asset+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Envia um NFT para o membro do grupo
async def claim(name, datatable):
    user_name = str(name).lower()
    dest_user = user_name
    datatable = "whitelist"

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.

    # Sketch Art Collection
    # private_key = constants.PRIVATE_KEY_ESABG
    # collection = "brsketchart1"
    # collection_wallet = "brsketchart1"
    # print(collection_wallet)
    # schema_NFT = "promo.stuff"
    # template_NFT = "758669"
    # image_NFT = "https://atomichub-ipfs.com/ipfs/QmTQNKaYvqjMVfQeXCYUfRxVMP9DbVHjqeqWbdDfaM6rGL"

    # Robopainter Collection
    private_key = constants.PRIVATE_KEY_BRSKETCHART1
    collection = "brsketchart1"
    collection_wallet = "brsketchart1"
    schema_NFT = "sketchart25"
    template_NFT = "894347"
    image_NFT = "https://ipfs.hivebp.io/preview?collection=brsketchart1&size=320&hash=QmY2m3j2AzU3yyzWHfxiezqU3yyzdXCeUGtMR4MAg6Q4hd"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=brsketchart1&owner=brsketchart1&page=1&limit=500&order=desc&sort=asset_id"

    # JustJanice Collection
    #private_key = constants.PRIVATE_KEY_SUGARQUEENJ2
    #collection = "justjanicejm"
    #collection_wallet = "sugarqueenj2"
    #schema_NFT = "sugarqueeny"
    #template_NFT = "734670"
    #image_NFT = "https://atomichub-ipfs.com/ipfs/QmcaK1agSqSZ6z1HJ2Bp6Db71BRwFe1tZPMUrs3WkWkDT3"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=justjanicejm&owner=sugarqueenj2&page=1&limit=500&order=desc&sort=asset_id"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET
    # LEMBRAR DE COMENTAR A OPÇÃO QUE NÃO SERÁ UTILIZADA

    '''
    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        schema_name = asset['schema']['schema_name']
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    #print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    #image_asset = await get_asset_image(list_assets[0])

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    #conecta com o banco de dados MySQL
    connection = await db.get_pool().acquire()

    cursor = await connection.cursor()
    # Localiza o registro do usuário
    sql = "SELECT * FROM whitelist WHERE username='"+dest_user+"'"
    await cursor.execute(sql)
    results = await cursor.fetchall()

    if len(results)>0:

        row = results[0]
        db_id, db_username, db_wallet, db_passholder, db_skart, db_claimed, db_next_token_claim, db_messages_sent = row
        recipient = db_wallet

        if passholdersonly == "Y":

            if db_passholder=="N" or db_passholder==None:

                registro = "Hi "+ user_name+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                if db_claimed>0:
                    registro = "Hi "+ user_name+"! You have already received your gift."
                else:

                    #assetsender.send_assets((asset2send), recipient)

                    send_transaction = assetsender.send_assets((asset2send), recipient)
                    print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))



                    sql = "UPDATE whitelist SET username = %s, wallet = %s, passholder=%s, skart=%s, claimed = %s, next_token_claim = %s, messages_sent = %s WHERE id = %s"
                    data = (db_username, db_wallet,db_passholder, db_skart, 1, db_next_token_claim, db_messages_sent, db_id)

                    await cursor.execute(sql, data)
                    await connection.commit()
                    recordsaffected = cursor.rowcount
                    registro = "Hi "+user_name+"! I just sent your gift to "+db_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:
            if db_claimed>0:
                registro = "Hi "+ user_name+"! You have already received your gift."
            else:

                #assetsender.send_assets((asset2send), recipient)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))

                sql = "UPDATE whitelist SET username = %s, wallet = %s, passholder=%s, skart=%s, claimed = %s, next_token_claim = %s, messages_sent = %s WHERE id = %s"
                data = (db_username, db_wallet,db_passholder, db_skart, 1, db_next_token_claim, db_messages_sent, db_id)
                await cursor.execute(sql, data)
                await connection.commit()
                recordsaffected = cursor.rowcount
                registro = "Hi "+user_name+"! I just sent your gift to "+db_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    # Fecha conexão com banco de dados
    await cursor.close()
    db.get_pool().release(connection)

    '''

    # OPÇÃO 02 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM GERANDO NOVOS NFTs (MINT)
    # LEMBRAR DE COMENTAR A OPÇÃO QUE NÃO SERÁ UTILIZADA

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]


        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_username+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                if user_claimed>0:
                    registro = "Hi "+ user_username+"! You have already received your gift."
                else:

                    print("Sending asset ID: ", template_NFT, " to: ",user_wallet)
                    send_transaction=assetsender.mint_assets(schema_NFT, template_NFT, user_wallet, 1)
                    user_data[5]=1
                    if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                        registro = "The claim NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                    else:
                        await updateData(user_data, datatable)
                        registro = "Hi "+user_username+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT

        else:
            if user_claimed>0:
                registro = "Hi "+ user_username+"! You have already received your gift."
            else:

                print("Sending asset ID: ", template_NFT, " to: ",user_wallet)
                send_transaction=assetsender.mint_assets(schema_NFT, template_NFT, user_wallet, 1)
                user_data[5]=1
                await updateData(user_data, datatable)
                registro = "Hi "+user_username+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT

    else:

        registro = "Hi "+ user_username+"! Please, whitelist your wax wallet with <b>/wax <i>wallet.wam</i></b> command (replace <i>wallet.wam</i> with your wax wallet)."

    return registro

# Compra um NFT para o membro do grupo
async def buy_NFT(name, datatable, text):
    if datatable != "whitelist":
        return "This command is not valid in this group."

    user_name = str(name).lower()
    #template_NFT = str(text[7:14])
    if text=="/skbuy" or text=="/skbuy@mr_sketchbot":
        return "Hi "+ user_name+"! Please, inform a valid template ID."
    else:
        command, template_NFT = text.split()

    if len(template_NFT)<6:
        return "Hi "+ user_name+"! Please, inform a valid template ID."

    #conecta com o banco de dados MySQL
    connection = await db.get_pool().acquire()
    cursor = await connection.cursor()
    sql = "SELECT * FROM templates WHERE (available = 'Y' OR available = 'P') AND template_id = '"+template_NFT+"' ORDER BY template_id DESC"
    await cursor.execute(sql)
    results = await cursor.fetchall()
    if len(results)>0:
        template = results[0]
        db_id, db_schema, db_template_id, db_name, db_issued_supply, db_max_supply, db_price, db_available, db_img = template
        schema_NFT = db_schema
        template_Price = round((float(db_price)),4)
    else:
        await cursor.close()
        db.get_pool().release(connection)
        return "Hi "+ user_name+"! Please, inform a valid template ID."

    # Fecha conexão com banco de dados
    await cursor.close()
    db.get_pool().release(connection)


    # Sketch Art Collection
    private_key = constants.PRIVATE_KEY_ESABG
    collection = "brsketchart1"
    collection_wallet = "brsketchart1"
    #schema_NFT = "promo.stuff"
    #template_NFT = "679189"

    # Robopainter Collection
    #private_key = constants.PRIVATE_KEY_BRSKETCHART1
    #collection = "robotpainter"
    #collection_wallet = "brsketchart1"
    #schema_NFT = "robopainting"
    # template_NFT = "679618"
    #template_Price = float(1.00000000)

    passholdersonly = "N"

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_username+"! For now this command is only for pass holders. Soon we will have some public sales.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax wallet.wam</b> command."

            else:

                if user_skart<template_Price:
                    registro = "Hi "+ user_username+"! You don't have enough balance."
                else:

                    user_data[4] = float(user_skart) - template_Price
                    image_asset = await get_template_image("brsketchart1",template_NFT)

                    assetsender.mint_assets(schema_NFT, template_NFT, user_wallet, 1)

                    await updateData(user_data, datatable)
                    registro = "Hi "+user_username+"! I just sent your NFT (Template ID: "+template_NFT+") to "+user_wallet+" wallet. \n"+image_asset

        else:
            if user_skart<template_Price:
                registro = "Hi "+ user_username+"! You don't have enough balance."
            else:

                user_data[4] = float(user_skart) - template_Price
                image_asset = await get_template_image("brsketchart1",template_NFT)

                assetsender.mint_assets(schema_NFT, template_NFT, user_wallet, 1)

                await updateData(user_data, datatable)
                registro = "Hi "+user_username+"! I just sent your NFT (Template ID: "+template_NFT+") to "+user_wallet+" wallet. \n"+image_asset

    else:
        registro = "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax <i>wallet.wam</i></b> command."

    await cursor.close()
    db.get_pool().release(connection)

    return registro

# Minera tokens
async def mine_token(user_id, name, sentiment, groupname):
    user_id_telegram = str(user_id).lower()
    user_name = str(name).lower()
    kindness = float(sentiment)
    time_between_raffles = timedelta(minutes=150)
    time_between_raffles_underground = timedelta(minutes=120)
    group=groupname
    status_message = ""
    if groupname == "exotickittyz":
        datatable = "exotickittyz"
    elif groupname == "doctordoom":
        datatable = "doctordoom"
    else:
        datatable = "whitelist"

    if sentiment>= 0.7:
        love_reward = round((float(0.1)*float(sentiment)),4)
    else:
        love_reward = float(0)

    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_vip=user_data[9]
        user_love=user_data[15]
        user_acum_love=user_data[16]

        if group=="exotickittyz" or group=="doctordoom":
            skart_tokenprize = round(float(0.01),4)

        else:
            user_XP = await xp_calculator(user_name,group)
            skart_tokenprize = round(float(user_XP/100*0.1),4)

        if kindness>0.4:
            skart_tokenprize = float(skart_tokenprize*2)
        else:
            skart_tokenprize = float(skart_tokenprize)


        # my_VIP = await get_assets(user_wallet,"brsketchart1","sketcherclub",template_VIP)

        if user_skart==None:
            user_data[4]=float(0)

        if user_vip=="Y":   #VIPs get double reward
            skart_tokenprize = float(skart_tokenprize*2)
            user_data[4]=float(user_skart)+float(skart_tokenprize)
            user_data[8]=float(user_acum_skart)+float(skart_tokenprize)
        elif user_passholder=="Y":
            skart_tokenprize = float(skart_tokenprize)
            user_data[4]=float(user_skart)+float(skart_tokenprize)
            user_data[8]=float(user_acum_skart)+float(skart_tokenprize)
        else:
            skart_tokenprize = float(0.0)
            user_data[4]=float(user_skart)+float(skart_tokenprize)
            user_data[8]=float(user_acum_skart)+float(skart_tokenprize)

        user_data[7] = user_messages_sent+1
        user_data[10] = user_id_telegram
        user_data[15] = float(user_love) + love_reward
        user_data[16] = float(user_acum_love) + love_reward

        #print(user_data[4],user_data[8],user_data[7],user_data[10])

        await updateData(user_data, datatable)


        # Atualiza parametros
        # conecta com o banco de dados MySQL
        connection = await db.get_pool().acquire()

        cursor = await connection.cursor()
        sql = "SELECT * FROM parameters"
        await cursor.execute(sql)
        results = await cursor.fetchall()
        row = results[0]
        db_messages, db_next_raffle, db_next_raffle_underground, db_jackpot = row
        db_messages = db_messages+1

        #print(round(db_jackpot,4))

        if group=="smellykoalaclan":

            if db_messages>100 or datetime.now()>db_next_raffle:
                db_next_raffle = datetime.now()+time_between_raffles
                db_messages=1
                #print("Sending gift to smellykoalaclan is unavailable for now.")
                status_message = await raffle_smellykoalaclan(user_username)

        elif group=="underground":
            if datetime.now()>db_next_raffle_underground:
                db_next_raffle_underground = datetime.now()+time_between_raffles_underground
                #print("Sending gift to Undergound Uprising is unavailable for now.")
                status_message = await raffle_underground(user_username)

        '''
        # Sending gifts to other groups is not Enabled
        elif group=="exotickittyz":
            # Uncomment these lines to enable send_raffle function.
            #db_next_raffle = datetime.now()+time_between_raffles
            #db_messages=1
            #status_message = await send_raffle(user_wallet)
        elif group=="sketchart":
            if user_passholder=="Y":
                # Uncomment these lines to enable send_raffle function.
                #db_next_raffle = datetime.now()+time_between_raffles
                #db_messages=1
                #status_message = await send_raffle(user_wallet)

        '''

        sql = "UPDATE parameters SET messages = %s, next_raffle = %s, next_raffle_underground = %s, jackpot = %s"
        data = (db_messages, db_next_raffle, db_next_raffle_underground, db_jackpot)
        await cursor.execute(sql, data)
        await connection.commit()
        recordsaffected = cursor.rowcount

        # Fecha conexão com banco de dados
        await cursor.close()
        db.get_pool().release(connection)

    return status_message

# Consulta saldo de tokens
async def balance_token(name,datatable):
    user_name = str(name).lower()

    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_vip=user_data[9]
        user_love=user_data[15]
        user_acum_love=user_data[16]

        tokens = str(round(user_skart,4))

        if user_skart==None:
            user_skart=float(0)
            info_balance = "You have no SKArt token balance yet.\n<i>Remember that only messages with six words or more are eligible.</i>"
        else:
            info_balance = "<b>USER BALANCE</b>\n"
            if user_vip=="Y":
                info_balance = info_balance + "\n👤 User : <b>"+user_username+"   💎VIP</b>"
            else:
                info_balance = info_balance + "\n👤 User : <b>"+user_username+"</b>"
            info_balance = info_balance + "\n💰 Wallet : <b>"+user_wallet+"</b>"
            info_balance = info_balance + "\n🎨 Current Balance : <b>"+str(round(user_skart,4))+ " SKART</b>"
            info_balance = info_balance + "\n🎨 Tokens received so far : "+str(round(user_acum_skart,4))+ " SKART"
            info_balance = info_balance + "\n❤️ LOVE : "+str(round(user_love,4))
            info_balance = info_balance +"\n\n<i>Only messages with six words or more are eligible for chat mining.</i>"
            info_balance = info_balance + "\n<i>You can use SKART to /skbuy items. \nClick /list to see the available items.</i>"
            info_balance = info_balance + "\n<i>You can /withdraw SKART tokens, stake it in the SKART token pool and earn WAX at WaxDao:\nhttps://waxdao.io/pool/skartwaxpool </i>"

    else:
        info_balance = "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax wallet.wam </b> command."

    return info_balance

# Enviar SkArt tokens para a conta do usuário no Banco de Dados
async def tip_tokens(name, datatable, text):
    #recipient = str(wallet[7:20]).lower()
    user_name = str(name).lower()
    if (text=="/sktip") or (text=="/sktip@mr_sketchbot"):
        return "Hi "+user_name+" ! You can tip tokens with: \n <b>/sktip <i>value @username</i></b> command (replace <i>value</i> with the quantity of SKArt tokens and <i>@username</i> with the username you want to gift)."
    else:
        command, token_quantity, recipient = text.split()
        recipient = recipient.lower()

    value_token_quantity = float(token_quantity)
    token_quantity = f'{value_token_quantity:10.8f}'

    # Localiza o registro do usuário recebedor
    recipient_data = await getData(recipient, datatable)
    if len(recipient_data)==0:
        return "Sorry. The destination username is not registered."

    # Localiza o registro do usuário doador
    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]


        if user_skart >= value_token_quantity:
            user_data[4] = float(user_skart) - value_token_quantity

            await updateData(user_data,datatable)
            registro = "🎁 "+user_username+" just sent "+token_quantity+" SkArt tokens to "+recipient+ "."

            # Localiza o registro do usuário recebedor
            recipient_data = await getData(recipient, datatable)
            if len(recipient_data)>0:
                recipient_data[4] = float(recipient_data[4]) + value_token_quantity
                recipient_data[8] = float(recipient_data[8]) + value_token_quantity

                await updateData(recipient_data, datatable)
                registro = "🎁 "+user_username+" just sent "+token_quantity+" SkArt tokens to "+recipient+ "."

            else:
                registro = "Wax wallet not found."

        else:
            registro = "Sorry "+ user_username+"! Your balance is insufficient. Please check your balance with /bal command."

    else:
        registro = "Hi "+ user_username+"! Please, whitelist your wax wallet with <b>/wax wallet.wam </b> command."


    return registro

# Enviar LOVE tokens para a conta do usuário no Banco de Dados
async def send_love(name, datatable, text):
    #recipient = str(wallet[7:20]).lower()
    user_name = str(name).lower()
    if (text=="/sendlove") or (text=="/sendlove@mr_sketchbot"):
        return "Hi "+user_name+" ! You can send LOVE with: \n <b>/sendlove <i>value @username</i></b> command (replace <i>value</i> with the quantity of $LOVE tokens and <i>@username</i> with the username you want to gift)."
    else:
        command, token_quantity, recipient = text.split()
        recipient = recipient.lower()

    value_token_quantity = float(token_quantity)
    token_quantity = f'{value_token_quantity:10.4f}'

    # Localiza o registro do usuário recebedor
    recipient_data = await getData(recipient, datatable)
    if len(recipient_data)==0:
        return "Sorry. The destination username is not registered."

    # Localiza o registro do usuário doador
    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_love=user_data[15]
        user_acum_love=user_data[16]


        if user_love >= value_token_quantity:
            user_data[15] = float(user_love) - value_token_quantity

            await updateData(user_data,datatable)

            # Localiza o registro do usuário recebedor
            recipient_data = await getData(recipient, datatable)
            if len(recipient_data)>0:
                recipient_data[15] = float(recipient_data[15]) + value_token_quantity
                recipient_data[16] = float(recipient_data[16]) + value_token_quantity

                await updateData(recipient_data, datatable)
                if value_token_quantity>1:
                    registro = "❤️ "+user_username+" just sent "+token_quantity+" $LOVE tokens to "+recipient+ "."
                else:
                    registro = "❤️ "+user_username+" just sent "+token_quantity+" $LOVE token to "+recipient+ "."

            else:
                registro = "Wax wallet not found."

        else:
            registro = "Sorry "+ user_username+"! Your balance is insufficient. Please check your balance with /bal command."

    else:
        registro = "Hi "+ user_username+"! Please, whitelist your wax wallet with <b>/wax wallet.wam </b> command."


    return registro

# Converte SKART para LOVE tokens
async def swap_skart2love(name,datatable,text):
    user_name = str(name).lower()
    if (text=="/skart2love") or (text=="/skart2love@mr_sketchbot"):
        return "Hi "+user_name+" ! You can swap SKART to LOVE with: \n <b>/skart2love <i>value</i></b>\nReplace <i>value</i> with the quantity of SKART tokens you want to swap to LOVE. \n1 SKART = 100 LOVE"
    else:
        command, token_quantity = text.split()

    value_token_quantity = float(token_quantity)
    token_quantity = f'{value_token_quantity:10.4f}'

    # Localiza o registro do usuário
    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_next_game=user_data[14]
        user_love=user_data[15]
        user_acum_love=user_data[16]

        if value_token_quantity>user_skart:
            message = "❗️Hi "+ user_username+"! You don't have enough SKART balance to swap."
        else:
            user_data[4] = float(user_skart) - float(value_token_quantity)
            user_data[15] = float(user_love) + float(value_token_quantity)*100
            user_data[16] = float(user_acum_love) + float(value_token_quantity)*100
            await updateData(user_data, datatable)
            message = "✅"+user_username+", you swapped "+str(value_token_quantity)+" SKART to "+str(round((value_token_quantity*100),4))+" LOVE tokens.\n<b>Current balances</b>\n🎨SKART : "+str(round(user_data[4],4))+"\n❤️LOVE : "+str(round(user_data[15],4))

    return message

# Converte LOVE para SKART tokens
async def swap_love2skart(name,datatable,text):
    user_name = str(name).lower()
    if (text=="/love2skart") or (text=="/love2skart@mr_sketchbot"):
        return "Hi "+user_name+" ! You can swap LOVE to SKART with: \n <b>/love2skart <i>value</i></b>\nReplace <i>value</i> with the quantity of LOVE tokens you want to swap to SKART. \n1 LOVE = 0.01 SKART"
    else:
        command, token_quantity = text.split()

    value_token_quantity = float(token_quantity)
    token_quantity = f'{value_token_quantity:10.4f}'

    # Localiza o registro do usuário
    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_next_game=user_data[14]
        user_love=user_data[15]
        user_acum_love=user_data[16]

        if value_token_quantity>user_love:
            message = "❗️Hi "+ user_username+"! You don't have enough LOVE balance to swap."
        else:
            user_data[15] = float(user_love) - float(value_token_quantity)
            user_data[4] = float(user_skart) + float(value_token_quantity)/100
            user_data[8] = float(user_acum_skart) + float(value_token_quantity)/100
            await updateData(user_data, datatable)
            message = "✅"+user_username+", you swapped "+str(value_token_quantity)+" LOVE to "+str(round((value_token_quantity/100),4))+" SKART tokens.\n<b>Current balances</b>\n🎨SKART : "+str(round(user_data[4],4))+"\n❤️LOVE : "+str(round(user_data[15],4))

    return message

# Faz o saque do saldo de tokens da conta no Telegram para a Wax wallet
async def withdrawn_tokens(name, datatable, text):
    user_name = str(name).lower()
    if text=="/withdraw" or text=="/withdraw@mr_sketchbot":
        return "Hi "+user_name+"\n<i>Please enter the amount you wish to withdraw.</i> \nYou can check your SKArt balance from the chat with the <b>/bal</b> command."
    else:
        command, token_quantity = text.split()

    registro = "Hi "+user_name

    value_token_quantity = float(token_quantity)
    token_quantity = f'{value_token_quantity:10.8f}'

    # Localiza o registro do usuário
    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]


        #if db_passholder=="Y":
        tokens = str(round(user_skart,4))
        recipient = user_wallet

        if value_token_quantity<2:
            return registro+"!\nThe minimum withdrawal amount is <b>2 SKArt</b>."

        if user_skart<value_token_quantity:
            return registro+"!\nYour balance of SKArt tokens is insufficient.\nYou can check your SKArt balance from the chat with the <b>/bal</b> command."
        else:

            parameters = "sktip "+token_quantity+" "+recipient
            registro = await tokens_to_wallet(user_name, datatable, parameters)
            if registro != "Error performing the withdrawal.":
                user_data[4] = float(user_skart) - value_token_quantity
                await updateData(user_data, datatable)

    else:
        registro = "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Faz o saque do saldo de tokens da conta no Telegram para a Wax wallet
async def withdraw_love(name, datatable, text):
    user_name = str(name).lower()
    if text=="/love2wallet" or text=="/love2wallet@mr_sketchbot":
        return "Hi "+user_name+"\n<i>Please enter the amount you wish to withdraw.</i> \nYou can check your $LOVE balance from the chat with the <b>/bal</b> command."
    else:
        command, token_quantity = text.split()

    registro = "Hi "+user_name

    value_token_quantity = float(token_quantity)
    token_quantity = f'{value_token_quantity:10.4f}'

    # Localiza o registro do usuário
    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_love=user_data[15]

        #if db_passholder=="Y":
        tokens = str(round(user_love,4))
        recipient = user_wallet

        if value_token_quantity<1:
            return registro+"!\nThe minimum withdrawal amount is <b>10 $LOVE</b>."

        if user_love<value_token_quantity:
            return registro+"!\nYour balance of $LOVE tokens is insufficient.\nYou can check your $LOVE balance from the chat with the <b>/bal</b> command."
        else:

            parameters = "sktip "+token_quantity+" "+recipient
            registro = await love_to_wallet(recipient, token_quantity)
            if registro != "Error performing the withdrawal.":
                user_data[15] = float(user_love) - value_token_quantity
                await updateData(user_data, datatable)

    else:
        registro = "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Enviar tokens para a wax wallet do usuário
async def tokens_to_wallet(name, datatable, text):
    try:
        #recipient = str(wallet[7:20]).lower()
        user_name = str(name).lower()
        command, token_quantity, recipient = text.split()
        recipient = recipient.lower()

        value_token_quantity = float(token_quantity)
        token_quantity = f'{value_token_quantity:10.8f}'

        data = [
            # In this case the account me.wam is transferring to account 'receiver'
            pyntelope.Data(name="from", value=pyntelope.types.Name("brsketchart1")),
            pyntelope.Data(name="to", value=pyntelope.types.Name(recipient)),
            pyntelope.Data(
                name="quantity", # Selects the 'quantity' field in this action, must be a valid field in the action
                value=pyntelope.types.Asset(token_quantity+" SKART"), # Asset type must be specified as 'quantity' requires the amount and currency type, which Asset includes
            ),
            pyntelope.Data(
                name="memo", # Selects the 'memo' field in this action, just an extra message with the transfer
                value=pyntelope.types.String("SKArt withdrawal from "+datatable), # String type is used for memo
            ),
        ]

        auth = pyntelope.Authorization(actor="brsketchart1", permission="active")

        action = pyntelope.Action(
            account="brsketchart1",
            name="transfer",
            data=data,
            authorization=[auth],
        )

        raw_transaction = pyntelope.Transaction(actions=[action])

        net = pyntelope.Net(host="https://wax.greymass.com")
        linked_transaction = raw_transaction.link(net=net)

        key = constants.PRIVATE_KEY_BRSKETCHART1
        signed_transaction = linked_transaction.sign(key=key)

        resp = signed_transaction.send()

        id_transaction = "https://waxblock.io/transaction/"+resp["transaction_id"]

        return "💰Congratulations "+user_name+"! \n<b>"+token_quantity+" SKArt</b> tokens were sent to the <b>"+recipient+ "</b> wallet.\nTransaction ID:\n"+id_transaction

    except Exception as e:
        print(f"Error: {e}")
        return "Error performing the withdrawal."

# Enviar LOVE tokens para a wax wallet do usuário
async def love_to_wallet(wallet, love_tokens):
    try:
        recipient = wallet.lower()
        value_love_token = float(love_tokens)
        token_quantity = f'{value_love_token:10.4f}'

        data = [
            # In this case the account me.wam is transferring to account 'receiver'
            pyntelope.Data(name="from", value=pyntelope.types.Name("brsketchart1")),
            pyntelope.Data(name="to", value=pyntelope.types.Name(recipient)),
            pyntelope.Data(
                name="quantity", # Selects the 'quantity' field in this action, must be a valid field in the action
                value=pyntelope.types.Asset(token_quantity+" LOVE"), # Asset type must be specified as 'quantity' requires the amount and currency type, which Asset includes
            ),
            pyntelope.Data(
                name="memo", # Selects the 'memo' field in this action, just an extra message with the transfer
                value=pyntelope.types.String("$LOVE is in the air!"), # String type is used for memo
            ),
        ]

        auth = pyntelope.Authorization(actor="brsketchart1", permission="active")

        action = pyntelope.Action(
            account="brsketchart1",   # Smart contract to tokem (eosio.token = WAX, wuffi = WUF, niftywizards = DUST, brsketchart1 = QUACK, SKART ou LOVE,  leefmaincorp = LEEF)
            name="transfer",
            data=data,
            authorization=[auth],
        )

        raw_transaction = pyntelope.Transaction(actions=[action])

        net = pyntelope.Net(host="https://wax.greymass.com")
        linked_transaction = raw_transaction.link(net=net)

        key = constants.PRIVATE_KEY_BRSKETCHART1
        signed_transaction = linked_transaction.sign(key=key)

        resp = signed_transaction.send()

        id_transaction = "https://waxblock.io/transaction/"+resp["transaction_id"]

        return "Transaction ID:\n"+id_transaction

    except Exception as e:
        print(f"Error: {e}")
        return "Error performing the withdrawal."

# Enviar WUF tokens para a wax wallet do usuário
async def wuf_to_wallet(wallet, wuf_tokens):
    try:
        recipient = wallet.lower()
        value_wuf_token = float(wuf_tokens)
        token_quantity = f'{value_wuf_token:10.4f}'

        data = [
            # In this case the account me.wam is transferring to account 'receiver'
            pyntelope.Data(name="from", value=pyntelope.types.Name("allcolors.gm")),
            pyntelope.Data(name="to", value=pyntelope.types.Name(recipient)),
            pyntelope.Data(
                name="quantity", # Selects the 'quantity' field in this action, must be a valid field in the action
                value=pyntelope.types.Asset(token_quantity+" WUF"), # Asset type must be specified as 'quantity' requires the amount and currency type, which Asset includes
            ),
            pyntelope.Data(
                name="memo", # Selects the 'memo' field in this action, just an extra message with the transfer
                value=pyntelope.types.String("Sketch Art WUF reward"), # String type is used for memo
            ),
        ]

        auth = pyntelope.Authorization(actor="allcolors.gm", permission="active")

        action = pyntelope.Action(
            account="wuffi",   # Smart contract to tokem (eosio.token = WAX, wuffi = WUF, niftywizards = DUST, brsketchart1 = QUACK ou SKART,  leefmaincorp = LEEF)
            name="transfer",
            data=data,
            authorization=[auth],
        )

        raw_transaction = pyntelope.Transaction(actions=[action])

        net = pyntelope.Net(host="https://wax.greymass.com")
        linked_transaction = raw_transaction.link(net=net)

        key = constants.PRIVATE_KEY_ALLCOLORS
        signed_transaction = linked_transaction.sign(key=key)

        resp = signed_transaction.send()

        id_transaction = "https://waxblock.io/transaction/"+resp["transaction_id"]

        return "Transaction ID:\n"+id_transaction

    except Exception as e:
        print(f"Error: {e}")
        return "Error performing the withdrawal."

# Enviar DUST tokens para a wax wallet do usuário
async def dust_to_wallet(wallet, dust_tokens):
    try:
        recipient = wallet.lower()
        value_dust_token = float(dust_tokens)
        token_quantity = f'{value_dust_token:10.4f}'

        data = [
            # In this case the account me.wam is transferring to account 'receiver'
            pyntelope.Data(name="from", value=pyntelope.types.Name("sugarqueenj2")),
            pyntelope.Data(name="to", value=pyntelope.types.Name(recipient)),
            pyntelope.Data(
                name="quantity", # Selects the 'quantity' field in this action, must be a valid field in the action
                value=pyntelope.types.Asset(token_quantity+" DUST"), # Asset type must be specified as 'quantity' requires the amount and currency type, which Asset includes
            ),
            pyntelope.Data(
                name="memo", # Selects the 'memo' field in this action, just an extra message with the transfer
                value=pyntelope.types.String("Sugar Queen DUST reward"), # String type is used for memo
            ),
        ]

        auth = pyntelope.Authorization(actor="sugarqueenj2", permission="active")

        action = pyntelope.Action(
            account="niftywizards",   # Smart contract to tokem (eosio.token = WAX, wuffi = WUF, niftywizards = DUST, brsketchart1 = QUACK ou SKART,  leefmaincorp = LEEF)
            name="transfer",
            data=data,
            authorization=[auth],
        )

        raw_transaction = pyntelope.Transaction(actions=[action])

        net = pyntelope.Net(host="https://wax.greymass.com")
        linked_transaction = raw_transaction.link(net=net)

        key = constants.PRIVATE_KEY_SUGARQUEENJ2
        signed_transaction = linked_transaction.sign(key=key)

        resp = signed_transaction.send()

        id_transaction = "https://waxblock.io/transaction/"+resp["transaction_id"]

        return "Transaction ID:\n"+id_transaction

    except Exception as e:
        print(f"Error: {e}")
        return "Sugar Queen DUST reward. Error performing the withdrawal."

# Enviar DUST tokens para os donos de Quest Master Enhancers
async def quest_to_wallet(wallet, dust_tokens):
    try:
        recipient = wallet.lower()
        value_dust_token = float(dust_tokens)
        token_quantity = f'{value_dust_token:10.4f}'

        data = [
            # In this case the account me.wam is transferring to account 'receiver'
            pyntelope.Data(name="from", value=pyntelope.types.Name("questmaster1")),
            pyntelope.Data(name="to", value=pyntelope.types.Name(recipient)),
            pyntelope.Data(
                name="quantity", # Selects the 'quantity' field in this action, must be a valid field in the action
                value=pyntelope.types.Asset(token_quantity+" DUST"), # Asset type must be specified as 'quantity' requires the amount and currency type, which Asset includes
            ),
            pyntelope.Data(
                name="memo", # Selects the 'memo' field in this action, just an extra message with the transfer
                value=pyntelope.types.String("Quest Master Enhancer DUST reward"), # String type is used for memo
            ),
        ]

        auth = pyntelope.Authorization(actor="questmaster1", permission="active")

        action = pyntelope.Action(
            account="niftywizards",   # Smart contract to tokem (eosio.token = WAX, wuffi = WUF, niftywizards = DUST, brsketchart1 = QUACK ou SKART,  leefmaincorp = LEEF)
            name="transfer",
            data=data,
            authorization=[auth],
        )

        raw_transaction = pyntelope.Transaction(actions=[action])

        net = pyntelope.Net(host="https://wax.greymass.com")
        linked_transaction = raw_transaction.link(net=net)

        key = constants.PRIVATE_KEY_QUESTMASTER1
        signed_transaction = linked_transaction.sign(key=key)

        resp = signed_transaction.send()

        id_transaction = "https://waxblock.io/transaction/"+resp["transaction_id"]

        return "Transaction ID:\n"+id_transaction

    except Exception as e:
        print(f"Error: {e}")
        return "Quest Master Enhancer DUST reward. Error performing the withdrawal."

# Enviar DUST tokens para os donos de Underground Master Enhancers
async def underground_to_wallet(wallet, dust_tokens):
    try:
        recipient = wallet.lower()
        value_dust_token = float(dust_tokens)
        token_quantity = f'{value_dust_token:10.4f}'

        data = [
            # In this case the account me.wam is transferring to account 'receiver'
            pyntelope.Data(name="from", value=pyntelope.types.Name("undergroundd")),
            pyntelope.Data(name="to", value=pyntelope.types.Name(recipient)),
            pyntelope.Data(
                name="quantity", # Selects the 'quantity' field in this action, must be a valid field in the action
                value=pyntelope.types.Asset(token_quantity+" DUST"), # Asset type must be specified as 'quantity' requires the amount and currency type, which Asset includes
            ),
            pyntelope.Data(
                name="memo", # Selects the 'memo' field in this action, just an extra message with the transfer
                value=pyntelope.types.String("Underground Enhancer DUST reward"), # String type is used for memo
            ),
        ]

        auth = pyntelope.Authorization(actor="undergroundd", permission="active")

        action = pyntelope.Action(
            account="niftywizards",   # Smart contract to tokem (eosio.token = WAX, wuffi = WUF, niftywizards = DUST, brsketchart1 = QUACK ou SKART,  leefmaincorp = LEEF)
            name="transfer",
            data=data,
            authorization=[auth],
        )

        raw_transaction = pyntelope.Transaction(actions=[action])

        net = pyntelope.Net(host="https://wax.greymass.com")
        linked_transaction = raw_transaction.link(net=net)

        key = constants.PRIVATE_KEY_UNDERGROUNDD
        signed_transaction = linked_transaction.sign(key=key)

        resp = signed_transaction.send()

        id_transaction = "https://waxblock.io/transaction/"+resp["transaction_id"]

        return "Transaction ID:\n"+id_transaction

    except Exception as e:
        print(f"Error: {e}")
        return "Underground Enhancer DUST reward. Error performing the withdrawal."


# Lista os NFT disponiveis para compra no grupo do Telegram
async def list_NFT(name):
    #user_wallet = str(wallet[5:20]).lower()
    user_name = str(name).lower()
    #conecta com o banco de dados MySQL
    connection = await db.get_pool().acquire()

    cursor = await connection.cursor()

    sql = "SELECT * FROM templates WHERE (available = 'Y' OR available = 'P') ORDER BY template_id DESC"
    await cursor.execute(sql)
    results = await cursor.fetchall()

    list_templates = []
    lista="<b>ID            Name                    Price (SkArt)  </b>\n"
    lista=lista+"-------------------------------------------\n"

    for template in results:
      db_id, db_schema, db_template_id, db_name, db_issued_supply, db_max_supply, db_price, db_available, db_img = template
      lista=lista+"<code>"+db_template_id+"</code>   "+db_name+"    <i>"+str(round(db_price,2))+"</i>  \n"
      list_templates.append(db_template_id)

    # Fecha conexão com banco de dados
    await cursor.close()
    db.get_pool().release(connection)

    # Embaralha a lista de números
    random.shuffle(list_templates)
    #print(list_templates[1])
    return lista

# Estatísticas da coleção
async def getCollectionStats():
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/collections/brsketchart1/stats"
    url= f"{API_BASE_URL}/atomicassets/v1/collections/brsketchart1/stats"
    #url = "https://wax.eosusa.io/atomicassets/v1/collections/brsketchart1/stats"

    # Send GET request
    response = await httpx_client.get(url)
    # Check if the request was successful
    if response.status_code == 200:
        data = response.json()
        Total_assets = data['data']['assets']
        return(Total_assets)

    else:
        return(0)
        print("Error:", response.status_code)

# Conta o numero de assets de um determinado template em uma wax wallet.
async def getCount(cod_template, wallet_add):
    #url = f"https://wax.api.atomicassets.io/atomicmarket/v1/assets?template_id={cod_template}&owner={wallet_add}&page=1&limit=300&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?template_id={cod_template}&owner={wallet_add}&page=1&limit=300&order=desc&sort=asset_id"
    #url = f"https://wax.eosusa.io/atomicmarket/v1/assets?template_id={cod_template}&owner={wallet_add}&page=1&limit=300&order=desc&sort=asset_id"
    # Send GET request
    response = await httpx_client.get(url)
    # Check if the request was successful
    if response.status_code == 200:
        data = response.json()
        count_Assets=len(data["data"])
        return(count_Assets)

    else:
        return(0)
        print("Error:", response.status_code)

# Conta número de NFTs da coleção em uma Wax wallet
async def getTotalNFT(wallet_add):
    #url = f"https://wax.api.atomicassets.io/atomicassets/v1/accounts/{wallet_add}/brsketchart1"
    url = f"{API_BASE_URL}/atomicassets/v1/accounts/{wallet_add}/brsketchart1"
    #url = f"https://wax.eosusa.io/atomicassets/v1/accounts/{wallet_add}/brsketchart1"

    # Send GET request
    response = await httpx_client.get(url)
    # Check if the request was successful
    if response.status_code == 200:
        data = response.json()
        schemas = data['data']['schemas']
        total_assets=0
        for schema in schemas:
            assets_do_schema = schema['assets']
            total_assets = total_assets + int(assets_do_schema)
        return (total_assets)
    else:
        return(0)
        print("Error:", response.status_code)

# Envia os NFT para todos os pass holders
async def airdrop_NFT(name, text):
    user_name = str(name).lower()

    # Sketch Art Collection
    #private_key = constants.PRIVATE_KEY_ESABG
    #collection = "brsketchart1"
    #collection_wallet = "brsketchart1"
    #schema_NFT = "promo.stuff"
    #template_NFT = "679189"

    # Robopainter Collection
    private_key = constants.PRIVATE_KEY_BRSKETCHART1
    collection = "robotpainter"
    collection_wallet = "brsketchart1"
    schema_NFT = "robopainting"
    template_NFT = "698531"

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    # Abre conexão com o banco de dados
    connection = await db.get_pool().acquire()
    cursor = await connection.cursor()
    # Localiza os registros dos VIP
    sql = "SELECT * FROM passholders WHERE type='VIP'"
    await cursor.execute(sql)
    vips = await cursor.fetchall()
    random.shuffle(vips)
    print("Total de VIPs: "+str(len(vips)))

    if len(vips)>0:
        for vip in vips:
            #template = results[0]
            db_cod, db_type, db_wax_wallet, db_assets = vip

            # Mint given number of same assets
            # assetsender.mint_assets(schema_NFT, template_NFT, db_wax_wallet, db_assets)
            print(str(db_wax_wallet)+",")
            # time.sleep(5)
    else:
        print("lista de passholders vazia")

    # Localiza os registros dos VIP2
    sql = "SELECT * FROM passholders WHERE type='VIP2'"
    await cursor.execute(sql)
    vips2 = await cursor.fetchall()
    random.shuffle(vips2)
    print("Total de VIPs 2: "+str(len(vips2)))

    if len(vips2)>0:
        for vip2 in vips2:
            #template = results[0]
            db_cod, db_type, db_wax_wallet, db_assets = vip2

            # Mint given number of same assets
            # assetsender.mint_assets(schema_NFT, template_NFT, db_wax_wallet, db_assets)
            print(str(db_wax_wallet)+",")
            # time.sleep(5)
    else:
        print("lista de passholders vazia")

    # Localiza os registros dos Communities
    sql = "SELECT * FROM passholders WHERE type='Community'"
    await cursor.execute(sql)
    communities = await cursor.fetchall()
    random.shuffle(communities)
    print("Total de Communities: "+str(len(communities)))

    if len(communities)>0:
        for community in communities:
            #template = results[0]
            db_cod, db_type, db_wax_wallet, db_assets = community

            # Mint given number of same assets
            # assetsender.mint_assets(schema_NFT, template_NFT, db_wax_wallet, db_assets)
            print(str(db_wax_wallet)+",")
            # time.sleep(5)
    else:
        print("lista de passholders vazia")

    await cursor.close()
    db.get_pool().release(connection)
    return "Foram enviados NFTs para todos os pass holders"

# Envia SKArt token reward para os pass holders
async def claim_reward(name, groupname):
    user_name = str(name).lower()
    datatable = groupname

    timebetweenclaims = timedelta(hours=24)
    wuf_tokens_reward = "<i>$WUF tokens rewards are for Sketch Art Pass holders only.</i>"
    dust_tokens_reward = "<i>$DUST tokens rewards are for SQJanice DUST enhancer holders only.</i>"
    quest_tokens_reward = "<i>$DUST tokens rewards are for Quest Master  DUST enhancer holders only.</i>"
    underground_tokens_reward = "<i>$DUST tokens rewards are for Underground DUST enhancer holders only.</i>"

    passholdersonly = "Y"
    dust_enhancer_owner = "N"
    quest_enhancer_owner = "N"
    underground_enhancer_owner = "N"



    # Localiza o registro do usuário
    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_next_game=user_data[14]

        dust_reward_value = await locate_DUST_Enhancer(user_wallet)
        quest_reward_value = await locate_Quest_Master(user_wallet)
        underground_reward_value = await locate_Underground(user_wallet)
        is_community_holder = await locate_Community_Pass(user_wallet)
        is_VIP_holder = await locate_VIP_Pass(user_wallet)
        if is_community_holder == "Y" or is_VIP_holder == "Y":
            user_passholder = "Y"

        # SKART daily reward
        if groupname=="exotickittyz" or groupname=="doctordoom":
            user_daily_reward = round(0.1,4)
        else:
            user_XP = await xp_calculator(user_name,groupname)
            user_daily_reward = round(float(user_XP/100*1),4)

        if dust_reward_value >=1:
            dust_enhancer_owner = "Y"
        else:
            dust_enhancer_owner = "N"

        if quest_reward_value >=1:
            quest_enhancer_owner = "Y"
        else:
            quest_enhancer_owner = "N"

        if underground_reward_value >=1:
            underground_enhancer_owner = "Y"
        else:
            underground_enhancer_owner = "N"


        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:
                if user_next_token_claim>datetime.now():
                    next_claim_time = user_next_token_claim - datetime.now()
                    registro = "Hi "+ user_name+"! \n"+str(round(next_claim_time.seconds/3600,2))+" hours remaining until next rewards claim."
                else:

                    # Envia DUST tokens se o usuário for dono de DUST Enhancer SQJanice
                    if dust_reward_value>0:
                        dust_tokens_reward = await dust_to_wallet(user_wallet, dust_reward_value)
                        if dust_tokens_reward == "Sugar Queen DUST reward. Error performing the withdrawal.":
                            registro_dust = "\nSugar Queen DUST reward. Error performing the withdrawal. Please, contact the collection owner."
                        else:
                            print(dust_reward_value,"DUST tokens sent to ",user_username, "SQJanice Enhancer holder")
                            registro_dust = "\n\n<i>You received "+str(dust_reward_value)+" DUST as SQJanice DUST Enhancer holder:</i>\n"+dust_tokens_reward
                    else:
                        registro_dust = " "

                    # Envia DUST tokens se o usuário for dono de Quest Master Enhancer
                    if quest_reward_value>0:
                        quest_tokens_reward = await quest_to_wallet(user_wallet, quest_reward_value)
                        if quest_tokens_reward == "Quest Master Enhancer DUST reward. Error performing the withdrawal.":
                            registro_quest = "\nQuest Master Enhancer DUST reward. Error performing the withdrawal. Please, contact the collection owner."
                        else:
                            print(quest_reward_value,"DUST tokens sent to ",user_username, "Quest Master Enhancer holder")
                            registro_quest = "\n\n<i>You received "+str(quest_reward_value)+" DUST as Quest Master DUST Enhancer holder:</i>\n"+quest_tokens_reward
                    else:
                        registro_quest = " "

                    # Envia DUST tokens se o usuário for dono de Underground Enhancer
                    if underground_reward_value>0:
                        underground_tokens_reward = await underground_to_wallet(user_wallet, underground_reward_value)
                        if underground_tokens_reward == "Underground Enhancer DUST reward. Error performing the withdrawal.":
                            registro_underground = "\nUnderground Enhancer DUST reward. Error performing the withdrawal. Please, contact the collection owner."
                        else:
                            print(underground_reward_value,"DUST tokens sent to ",user_username, "Underground Enhancer holder")
                            registro_underground = "\n\n<i>You received "+str(underground_reward_value)+" DUST as Underground DUST Enhancer holder:</i>\n"+underground_tokens_reward
                    else:
                        registro_underground = " "

                    if dust_reward_value<=0 and quest_reward_value<=0 and underground_reward_value<=0:
                        registro = "Sorry "+ user_name+"! Only Pass and DU$T Enhancer holders can claim token rewards.\nIf you are a pass or DU$T enhancer holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."
                    else:
                        registro = "Hi "+user_name+"!"+registro_dust+registro_quest+registro_underground

                    user_data[6] = datetime.now()+timebetweenclaims
                    await updateData(user_data, datatable)

            else:

                if user_next_token_claim>datetime.now():
                    next_claim_time = user_next_token_claim - datetime.now()
                    registro = "Hi "+ user_name+"! \n"+str(round(next_claim_time.seconds/3600,2))+" hours remaining until next rewards claim."
                else:

                    if groupname=="exotickittyz" or groupname=="doctordoom":
                        user_daily_reward = round(0.1,4)
                        registro = "Hi "+user_name+"! You received <b>"+str(user_daily_reward)+" SKArt</b>. \nUse the /bal command to check your balance in chat."
                    else:
                        user_XP = await xp_calculator(user_name,groupname)
                        user_daily_reward = round(float(user_XP/100*1),4)

                        wuf_tokens_reward = await wuf_to_wallet(user_wallet, wuf_reward_value)
                        print(wuf_reward_value,"WUF tokens sent to ",user_username,"Sketch Pass holder")

                        if dust_reward_value>0:
                            dust_tokens_reward = await dust_to_wallet(user_wallet, dust_reward_value)
                            if dust_tokens_reward == "Sugar Queen DUST reward. Error performing the withdrawal.":
                                registro_dust = "\nSugar Queen DUST reward. Error performing the withdrawal. Please, contact the collection owner."
                            else:
                                print(dust_reward_value,"DUST tokens sent to ",user_username, "SQJanice Enhancer holder")
                                registro_dust = "\n\n<i>You received "+str(dust_reward_value)+" DUST as SQJanice DUST Enhancer holder:</i>\n"+dust_tokens_reward
                        else:
                            registro_dust = " "

                        if quest_reward_value>0:
                            quest_tokens_reward = await quest_to_wallet(user_wallet, quest_reward_value)
                            if quest_tokens_reward == "Quest Master Enhancer DUST reward. Error performing the withdrawal.":
                                registro_quest = "\nQuest Master Enhancer DUST reward. Error performing the withdrawal. Please, contact the collection owner."
                            else:
                                print(quest_reward_value,"DUST tokens sent to ",user_username, "Quest Master Enhancer holder")
                                registro_quest = "\n\n<i>You received "+str(quest_reward_value)+" DUST as Quest Master DUST Enhancer holder:</i>\n"+quest_tokens_reward
                        else:
                            registro_quest = " "


                        if underground_reward_value>0:
                            underground_tokens_reward = await underground_to_wallet(user_wallet, underground_reward_value)
                            if underground_tokens_reward == "Underground Enhancer DUST reward. Error performing the withdrawal.":
                                registro_underground = "\nUnderground Enhancer DUST reward. Error performing the withdrawal. Please, contact the collection owner."
                            else:
                                print(underground_reward_value,"DUST tokens sent to ",user_username, "Underground Enhancer holder")
                                registro_underground = "\n\n<i>You received "+str(underground_reward_value)+" DUST as Underground DUST Enhancer holder:</i>\n"+underground_tokens_reward
                        else:
                            registro_underground = " "


                        registro = "Hi "+user_name+"! You received <b>"+str(user_daily_reward)+" SKArt</b>. \nUse the /bal command to check your balance in chat.\n\n<i>Sketch Art Pass holders special 3,000 $WUF bonus:</i>\n"+wuf_tokens_reward+registro_dust+registro_quest+registro_underground

                    user_data[3] = user_passholder
                    user_data[4] = float(user_skart)+float(user_daily_reward)
                    user_data[6] = datetime.now()+timebetweenclaims
                    user_data[8]=float(user_acum_skart)+float(user_daily_reward)

                    await updateData(user_data, datatable)


        else:
            if user_next_token_claim>datetime.now():
                next_claim_time = user_next_token_claim - datetime.now()
                registro = "Hi "+ user_name+"! \n"+str(round(next_claim_time.seconds/3600,2))+" hours remaining until next claim."
            else:
                if groupname=="exotickittyz" or groupname=="doctordoom":
                    user_daily_reward = round(0.1,4)
                else:
                    user_XP = await xp_calculator(user_name,groupname)
                    user_daily_reward = round(float(user_XP/100*1),4)

                    if dust_enhancer_owner=="Y":
                        dust_tokens_reward = await dust_to_wallet(user_wallet, dust_reward_value)

                user_data[4] = float(user_skart)+float(user_daily_reward)
                user_data[6] = datetime.now()+timebetweenclaims
                user_data[8]=float(user_acum_skart)+float(user_daily_reward)

                await updateData(user_data, datatable)
                registro = "Hi "+user_name+"! You received <b>"+str(user_daily_reward)+" SKArt</b>. \nUse the /bal command to check your balance in chat.\n\n<i>DUST Enhancer holders special 10 DUST reward:</i>\n"+dust_tokens_reward

    else:
        registro = "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax <i>wallet.wam</i></b> command (replace <i>wallet.wam</i> with your wax wallet)."

    return registro

# Send a suprise NFT gift
async def send_raffle(wallet):
    user_wallet = wallet

    #conecta com o banco de dados MySQL
    connection = await db.get_pool().acquire()

    cursor = await connection.cursor()

    # Recupera a lista de templates
    sql = "SELECT * FROM templates WHERE available = 'P' ORDER BY template_id DESC"
    await cursor.execute(sql)
    results = await cursor.fetchall()
    list_templates = []

    for template in results:
      db_id, db_schema, db_template_id, db_name, db_issued_supply, db_max_supply, db_price, db_available, db_img = template
      list_templates.append(db_template_id)

    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_templates)
    template_id = list_templates[1]


    # Recupera dados do template
    sql = "SELECT * FROM templates WHERE template_id = '"+template_id+"'"
    await cursor.execute(sql)
    results = await cursor.fetchall()

    for template in results:
      db_id, db_schema, db_template_id, db_name, db_issued_supply, db_max_supply, db_price, db_available, db_img = template
      schema_NFT = db_schema
      name_NFT = db_name
      image_NFT = db_img

    # Fecha conexão com banco de dados
    await cursor.close()
    db.get_pool().release(connection)

    # Sketch Art Collection
    private_key = constants.PRIVATE_KEY_ESABG
    collection = "brsketchart1"
    collection_wallet = "brsketchart1"

    # Robopainter Collection
    #private_key = constants.PRIVATE_KEY_BRSKETCHART1
    #collection = "robotpainter"
    #collection_wallet = "brsketchart1"
    #schema_NFT = "robopainting"
    #template_NFT = "665186"

    passholdersonly = "Y"

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)
    assetsender.mint_assets(schema_NFT, template_id, user_wallet, 1)

    registro = user_wallet+" received "+name_NFT+".\n"+image_NFT
    return registro

# NÃO ESTÁ MAIS EM USO - Inclui ou atualiza a informações de usuário Telegram do player na base de dados
async def my_userdata(id_user, id_chat):
    my_UserID = str(id_user)
    my_Chat = str(id_chat)

    #conecta com o banco de dados MySQL
    connection = await db.get_pool().acquire()

    cursor = await connection.cursor()

    sql = "SELECT * FROM userinfo WHERE user_id='"+str(my_UserID)+"'"
    await cursor.execute(sql)
    results = await cursor.fetchall()

    if len(results)>0:
        # Localiza o registro do usuário para atualização
        row = results[0]
        db_cod, db_user_id, db_chatid = row
        sql = "UPDATE userinfo SET user_id = %s, chat_id = %s WHERE cod = %s"
        data = (my_UserID, my_Chat, db_cod)
        await cursor.execute(sql, data)
        await connection.commit()
        recordsaffected = cursor.rowcount

    else:
        # Insere novo usuário
        sql = "INSERT INTO userinfo (user_id, chat_id) VALUES (%s, %s)"
        data = (my_UserID, my_Chat)
        await cursor.execute(sql, data)
        await connection.commit()
        await cursor.close()
        db.get_pool().release(connection)

    # Fecha conexão com banco de dados
    await cursor.close()
    db.get_pool().release(connection)

    message = "Userinfo updated for Userid: "+str(my_UserID)+" Chat ID: "+ str(my_Chat)
    return message

# Jogo de Senha
async def senha(name, datatable, text):
    text = text.lower()
    user_name = str(name).lower()
    list_tentativa=[]
    for numero in text:
        if (int(numero)>9) or (int(numero)<1):
            return "<b>Error: The password has 6 digits (numbers 1 to 9)</b>. \nUse the <b>/pass <i>999999</i> </b>command (replace <i>999999</i> with your password attempt)."
        list_tentativa.append(numero)

    if (len(set(list_tentativa)))!= (len(list_tentativa)):
        return "<b>Error: The password does not contain repeated numbers. \nIt has 6 digits (numbers 1 to 9)</b>. \nUse the <b>/pass <i>999999</i> </b>command (replace <i>999999</i> with your password attempt)."

    #conecta com o banco de dados MySQL

    user_data = await getData(user_name, datatable)

    if len(user_data)>0:

        password=str(user_data[11])
        user_attempts = user_data[12]+1
        user_victories = user_data[13]
        user_skart=float(user_data[4])
        user_acum_skart=float(user_data[8])

        pass1 = password[0]
        pass2 = password[1]
        pass3 = password[2]
        pass4 = password[3]
        pass5 = password[4]
        pass6 = password[5]

        numbers = {
            1: "1️⃣",
            2: "2️⃣",
            3: "3️⃣",
            4: "4️⃣",
            5: "5️⃣",
            6: "6️⃣",
            7: "7️⃣",
            8: "8️⃣",
            9: "9️⃣"
        }

        bigdigit1 = numbers.get(int(pass1))
        bigdigit2 = numbers.get(int(pass2))
        bigdigit3 = numbers.get(int(pass3))
        bigdigit4 = numbers.get(int(pass4))
        bigdigit5 = numbers.get(int(pass5))
        bigdigit6 = numbers.get(int(pass6))
        password_big = bigdigit1+bigdigit2+bigdigit3+bigdigit4+bigdigit5+bigdigit6

        tent1 = text[0]
        tent2 = text[1]
        tent3 = text[2]
        tent4 = text[3]
        tent5 = text[4]
        tent6 = text[5]

        bigtent1 = numbers.get(int(tent1))
        bigtent2 = numbers.get(int(tent2))
        bigtent3 = numbers.get(int(tent3))
        bigtent4 = numbers.get(int(tent4))
        bigtent5 = numbers.get(int(tent5))
        bigtent6 = numbers.get(int(tent6))
        tentativa_big = bigtent1+bigtent2+bigtent3+bigtent4+bigtent5+bigtent6

        resultado=[]

        if tent1==pass1:
            resultado.append("🟢")
        elif tent1==pass2:
            resultado.append("🟡")
        elif tent1==pass3:
            resultado.append("🟡")
        elif tent1==pass4:
            resultado.append("🟡")
        elif tent1==pass5:
            resultado.append("🟡")
        elif tent1==pass6:
            resultado.append("🟡")
        else:
            resultado.append("🔴")

        if tent2==pass1:
            resultado.append("🟡")
        elif tent2==pass2:
            resultado.append("🟢")
        elif tent2==pass3:
            resultado.append("🟡")
        elif tent2==pass4:
            resultado.append("🟡")
        elif tent2==pass5:
            resultado.append("🟡")
        elif tent2==pass6:
            resultado.append("🟡")
        else:
            resultado.append("🔴")

        if tent3==pass1:
            resultado.append("🟡")
        elif tent3==pass2:
            resultado.append("🟡")
        elif tent3==pass3:
            resultado.append("🟢")
        elif tent3==pass4:
            resultado.append("🟡")
        elif tent3==pass5:
            resultado.append("🟡")
        elif tent3==pass6:
            resultado.append("🟡")
        else:
            resultado.append("🔴")

        if tent4==pass1:
            resultado.append("🟡")
        elif tent4==pass2:
            resultado.append("🟡")
        elif tent4==pass3:
            resultado.append("🟡")
        elif tent4==pass4:
            resultado.append("🟢")
        elif tent4==pass5:
            resultado.append("🟡")
        elif tent4==pass6:
            resultado.append("🟡")
        else:
            resultado.append("🔴")

        if tent5==pass1:
            resultado.append("🟡")
        elif tent5==pass2:
            resultado.append("🟡")
        elif tent5==pass3:
            resultado.append("🟡")
        elif tent5==pass4:
            resultado.append("🟡")
        elif tent5==pass5:
            resultado.append("🟢")
        elif tent5==pass6:
            resultado.append("🟡")
        else:
            resultado.append("🔴")

        if tent6==pass1:
            resultado.append("🟡")
        elif tent6==pass2:
            resultado.append("🟡")
        elif tent6==pass3:
            resultado.append("🟡")
        elif tent6==pass4:
            resultado.append("🟡")
        elif tent6==pass5:
            resultado.append("🟡")
        elif tent6==pass6:
            resultado.append("🟢")
        else:
            resultado.append("🔴")

        if password==text:

            if user_attempts <= 2:
                password_reward = float(0.5)
            elif user_attempts == 3:
                password_reward = float(0.10)
            elif user_attempts == 4:
                password_reward = float(0.05)
            else:
                password_reward = float(0.02)

            user_data[11]=await create_password()
            user_data[12]=0
            user_data[13]=user_victories+1
            user_data[4]=user_skart + password_reward
            user_data[8]=user_acum_skart+ password_reward
            result = "<b>Congratulations, "+name+"!</b> 🥳\nYou've guessed the password after "+str(user_attempts)+" attempts!\n"+ "🟢🟢🟢🟢🟢🟢\n "+password_big
            result = result+"\nNow you have "+str(round(user_data[13],4))+" victories!"
            result = result+"\n💰You've received <b>"+str(round(password_reward,4))+" SKART</b>.\n💰Your balance is "+str(round(user_data[4],4))+" SKART."

            #print(new_password)
            #conecta com o banco de dados MySQL
            await updateData(user_data, datatable)

        else:
            result = "<b>Password incorrect!</b>\n"+resultado[0]+resultado[1]+resultado[2]+resultado[3]+resultado[4]+resultado[5]+"\n"+tentativa_big
            result = result + "\n\n🟢Right number in the right position"
            result = result + "\n🟡Right number in the wrong position"
            result = result + "\n🔴Number is not part of the password"
            result = result + "\n\n"+name+" has "+str(user_attempts)+" attempt(s)"
            user_data[12]=user_attempts
            #conecta com o banco de dados MySQL
            await updateData(user_data, datatable)

    else:
        result = "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax <i>wallet.wam</i></b> command (replace <i>wallet.wam</i> with your wax wallet)."

    return result

# Gera uma nova senha para o jogo Senha
async def create_password():

    digitos = [1,2,3,4,5,6,7,8,9]
    random.shuffle(digitos)

    new_password = str(digitos[0])+str(digitos[1])+str(digitos[2])+str(digitos[3])+str(digitos[4])+str(digitos[5])
    return new_password

# Apresentas as estatísiticas e informações do usuário
async def user_stats(name, datatable):
    user_name = str(name).lower()
    registro = "Hi "+user_name

    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_vip=user_data[9]
        user_love=user_data[15]
        user_acum_love=user_data[16]

        totalNFT_Collection = int(await getCollectionStats())
        totalMessages = int(await getTotalMessages())

        user_XP = await xp_calculator(user_name,datatable)
        user_daily_reward = round(float(user_XP/100*1),4)

        tokens = str(round(user_skart,4))
        acum_tokens = str(round(user_acum_skart,4))

        if user_vip=="Y":
            registro = "👤 <b>User:</b> "+user_name+"   💎<b>VIP</b>"
        else:
            registro = "👤 <b>User:</b> "+user_name
        registro = registro +"\n👝 <b>Wallet:</b> "+user_wallet
        if user_passholder=="Y":
            registro = registro +"\n🎨 <b>Pass holder:</b> ✅"
            minimum_skart_per_message = round(float(user_XP/100*0.1*2),4)
        else:
            registro = registro +"\n🎨 <b>Pass holder:</b> ❌"
            minimum_skart_per_message = round(float(user_XP/100*0.1),4)
        registro = registro +"\n🏅 <b>XP points:</b> "+str(round(user_XP,1))
        registro = registro +"\n❤️ <b>LOVE:</b> "+str(round(user_love,4))
        registro = registro +"\n💰 <b>Balance:</b> "+tokens+" SKArt"
        registro = registro +"\n💰 <b>Total received so far:</b> "+acum_tokens+" SKArt"
        registro = registro +"\n✍️ <b>Valid Messages:</b> "+ str(user_messages_sent)
        registro = registro +"\n⛏ <b>Mining power: "+str(minimum_skart_per_message)+" SKArt per valid message</b>"
        if user_passholder=="Y":
            registro = registro +"\n💰 <b>Daily /reward : </b>"+str(user_daily_reward)+" SKArt"
        else:
            registro = registro +"\n<b>Get you Pass and earn daily "+str(user_daily_reward)+" SKArt tokens /reward</b>"

        registro = registro +"\n \n<i>Use the /skhelp command to know how to use your SKArt tokens and check other available commands.</i>"

    else:
        registro = "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax wallet.wam </b> command."

    return registro


###################################################################################
#
# Aqui serão incluídos apenas as funções a serem usadas pela coleção ByJurassicfx
#
###################################################################################

# Envia um NFT para o membro do grupo ByJUrassic
async def claim_byjurassic(name, datatable):
    user_name = str(name).lower()
    dest_user = user_name

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.

    # ByJurassic Collection
    private_key = constants.PRIVATE_KEY_BYJURASSIC23
    collection = "byjurassicfx"
    collection_wallet = "byjurassic23"
    schema_NFT = "hot.collabs"
    template_NFT = "815526"
    image_NFT = "https://atomichub-ipfs.com/ipfs/QmYtT9WTNwAnNZtQCcS4AjX41eDjyprxV1zwW5eGGu5bcc"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=byjurassicfx&owner=byjurassic23&page=1&limit=500&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?collection_name=byjurassicfx&owner=byjurassic23&page=1&limit=500&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?collection_name=byjurassicfx&owner=byjurassic23&page=1&limit=500&order=desc&sort=asset_id"

    try:
        response = requests.head(image_NFT, timeout=5)
        # Se o status não for 200 (OK), usamos a imagem local
        if response.status_code != 200:
            image_NFT = "generic_NFT.png"
    except Exception:
        # Caso ocorra erro de conexão, timeout ou DNS
        image_NFT = "generic_NFT.png"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET

    try:

        # Send a GET request to the API endpoint
        response = await httpx_client.get(url)

        # Check if the request was successful (status code 200)
        if response.status_code == 200:
            data = response.json()
        else:
            return "🤖 It seems that the gift chest is empty."
       # Extract template_id and assets from the parsed data
        assets = data['data']
        total_assets=0
        list_assets = []
        asset2send = []
        for asset in assets:
            asset_id = str(asset['asset_id'])
            schema_name = asset['schema']['schema_name']
            total_assets = total_assets + 1
            #print("Asset ID:", asset_id)
            #print("Schema:", schema_name)
            list_assets.append(asset_id)
        print("Total Assets", str(total_assets))
        if total_assets==0:
            return "🤖 It seems that the gift chest is empty."
        # Embaralha a lista de templates e seleciona o template a ser enviado
        random.shuffle(list_assets)
        asset2send.append(list_assets[0])
        #image_asset = get_asset(list_assets[0])

        # Create object
        assetsender = AssetSender(collection, collection_wallet, private_key)

        user_data = await getData(dest_user, datatable)

        if len(user_data)>0:
            user_id=user_data[0]
            user_username=user_data[1]
            user_wallet=user_data[2]
            user_passholder=user_data[3]
            user_skart=user_data[4]
            user_claimed=user_data[5]
            user_next_token_claim=user_data[6]
            user_messages_sent=user_data[7]


            recipient = user_wallet

            if passholdersonly == "Y":

                if user_passholder=="N" or user_passholder==None:

                    registro = "Hi "+ user_name+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

                else:

                    if user_claimed>0:
                        registro = "Hi "+ user_name+"! You have already received your gift."
                    else:

                        #assetsender.send_assets((asset2send), recipient)
                        send_transaction = assetsender.send_assets((asset2send), recipient)
                        print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                        if str(send_transaction[1])=="False":
                            registro = "The claim NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                        else:
                            await updateData(user_data, datatable)
                            #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                            registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

            else:
                if user_claimed>0:
                    registro = "Hi "+ user_name+"! You have already received your gift."
                else:

                    #assetsender.send_assets((asset2send), recipient)
                    send_transaction = assetsender.send_assets((asset2send), recipient)
                    print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                    if str(send_transaction[1])=="False":
                        registro = "The claim NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                    else:

                        await updateData(user_data, datatable)
                        #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                        registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:
            registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

        return registro

    except Exception as e:
        print(f"Error: {e}")
        return "⚠️Error sending the NFT."


###################################################################################
#
# Aqui serão incluídos apenas as funções a serem usadas pela coleção ValeriosHouse
#
###################################################################################

# Envia um NFT para o membro do grupo ValeriosHouse
async def claim_valerios(name, datatable):
    user_name = str(name).lower()
    dest_user = user_name

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.

    # ByJurassic Collection
    private_key = constants.PRIVATE_KEY_VALERIOHOUS3
    collection = "valerioworld"
    collection_wallet = "valeriohous3"
    schema_NFT = "newsketches"
    template_NFT = "777616"
    image_NFT = "https://atomichub-ipfs.com/ipfs/QmSiKavsPwkh3Y8MmFr9sp67w3hm3sXghaqQs1isfR2ZWD"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=byjurassicfx&owner=byjurassic23&page=1&limit=500&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?collection_name=valerioworld&owner=valeriohous3&page=1&limit=500&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?collection_name=valerioworld&owner=valeriohous3&page=1&limit=500&order=desc&sort=asset_id"

    try:
        response = requests.head(image_NFT, timeout=5)
        # Se o status não for 200 (OK), usamos a imagem local
        if response.status_code != 200:
            image_NFT = "generic_NFT.png"
    except Exception:
        # Caso ocorra erro de conexão, timeout ou DNS
        image_NFT = "generic_NFT.png"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        schema_name = asset['schema']['schema_name']
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    #print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    #image_asset = get_asset(list_assets[0])

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]


        recipient = user_wallet

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_name+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                if user_claimed>0:
                    registro = "Hi "+ user_name+"! You have already received your gift."
                else:

                    #assetsender.send_assets((asset2send), recipient)
                    send_transaction = assetsender.send_assets((asset2send), recipient)
                    print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                    if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                        registro = "The claim NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                    else:

                        await updateData(user_data, datatable)
                        #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                        registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:
            if user_claimed>0:
                registro = "Hi "+ user_name+"! You have already received your gift."
            else:

                #assetsender.send_assets((asset2send), recipient)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                    registro = "The claim NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                else:
                    await updateData(user_data, datatable)
                    #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                    registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Envia um NFT existente na wallet valeriohous3
async def send_valerios(name, text):
    user_name = str(name).lower()
    if text=="/send" or text=="/send@mr_sketchbot":
        return "Hi "+user_name+"\n<i>Enter the username to whom you want to send an NFT as a gift.</i> \nYou can send a NFT with the <b>/send</b> <i>@username</i> command."
    else:
        command, dest_user = text.split()
        dest_user = dest_user.lower()

    datatable = "whitelist"
    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.


    # Valerioworld Collection
    private_key = constants.PRIVATE_KEY_VALERIOHOUS3
    #collection = "justjanicejm"
    collection_wallet = "valeriohous3"
    #schema_NFT = "sugarqueeny"
    #template_NFT = "734670"
    #image_NFT = "https://atomichub-ipfs.com/ipfs/QmcaK1agSqSZ6z1HJ2Bp6Db71BRwFe1tZPMUrs3WkWkDT3"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?owner=valeriohous3&page=1&limit=100&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?owner=valeriohous3&page=1&limit=100&order=desc&sort=asset_id"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET
    # LEMBRAR DE COMENTAR A OPÇÃO QUE NÃO SERÁ UTILIZADA

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    #print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    collection = await get_asset_collection(list_assets[0])
    print(collection)

    try:
        image_NFT = await get_asset_image(list_assets[0])
    except Exception as e:
        image_NFT=""
        print(f"Error: {e}")

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]

        recipient = user_wallet

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_username+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                assetsender.send_assets((asset2send), recipient)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                    registro = "The send NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                else:
                    await updateData(user_data, datatable)
                    registro = "Hi "+user_username+"! I just sent you a special gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:

            #assetsender.send_assets((asset2send), recipient)
            send_transaction = assetsender.send_assets((asset2send), recipient)
            print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
            if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                registro = "The send NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
            else:
                await updateData(user_data, datatable)
                registro = "Hi "+user_username+"! I just sent you a special gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro


###################################################################################
#
# Aqui serão incluídos apenas as funções a serem usadas pela coleção EXOTICKITTY5
#
###################################################################################

# Envia um NFT para o membro do grupo Exotickittyz
async def claim_exotickittyz(name):
    user_name = str(name).lower()
    dest_user = user_name
    datatable = "exotickittyz"

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.

    # ByJurassic Collection
    private_key = constants.PRIVATE_KEY_EXOTICKITTY5
    collection = "exotickittyz"
    collection_wallet = "exotickitty5"
    schema_NFT = "ogkittys"
    template_NFT = "777833"
    image_NFT = "https://atomichub-ipfs.com/ipfs/QmYWFqZkE7KPHkDSTvrmRK33ksNqfGWCPoGwFKPbhUQd5P"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=byjurassicfx&owner=byjurassic23&page=1&limit=500&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?collection_name=exotickittyz&owner=exotickitty5&page=1&limit=500&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?collection_name=exotickittyz&owner=exotickitty5&page=1&limit=500&order=desc&sort=asset_id"

    try:
        response = requests.head(image_NFT, timeout=5)
        # Se o status não for 200 (OK), usamos a imagem local
        if response.status_code != 200:
            image_NFT = "generic_NFT.png"
    except Exception:
        # Caso ocorra erro de conexão, timeout ou DNS
        image_NFT = "generic_NFT.png"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        schema_name = asset['schema']['schema_name']
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    #print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    #image_asset = get_asset(list_assets[0])

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]


        recipient = user_wallet

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_name+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                if user_claimed>0:
                    registro = "Hi "+ user_name+"! You have already received your gift."
                else:

                    #assetsender.send_assets((asset2send), recipient)
                    send_transaction = assetsender.send_assets((asset2send), recipient)
                    print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                    if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                        registro = "The NFT claim transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                    else:
                        await updateData(user_data, datatable)
                        #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                        registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:
            if user_claimed>0:
                registro = "Hi "+ user_name+"! You have already received your gift."
            else:

                #assetsender.send_assets((asset2send), recipient)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                    registro = "The NFT claim transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                else:
                    await updateData(user_data, datatable)
                    #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                    registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Envia um NFT existente na wallet Exotickittyz
async def send_exotickittyz(name, text):
    user_name = str(name).lower()
    if text=="/send" or text=="/send@mr_sketchbot":
        return "Hi "+user_name+"\n<i>Enter the username to whom you want to send an NFT as a gift.</i> \nYou can send a NFT with the <b>/send</b> <i>@username</i> command."
    else:
        command, dest_user = text.split()
        dest_user = dest_user.lower()

    datatable = "exotickittyz"

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.


    # Valerioworld Collection
    private_key = constants.PRIVATE_KEY_EXOTICKITTY5
    #collection = "justjanicejm"
    collection_wallet = "exotickitty5"
    #schema_NFT = "sugarqueeny"
    #template_NFT = "734670"
    #image_NFT = "https://atomichub-ipfs.com/ipfs/QmcaK1agSqSZ6z1HJ2Bp6Db71BRwFe1tZPMUrs3WkWkDT3"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?owner=exotickitty5&page=1&limit=100&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?owner=exotickitty5&page=1&limit=100&order=desc&sort=asset_id"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET
    # LEMBRAR DE COMENTAR A OPÇÃO QUE NÃO SERÁ UTILIZADA

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    #print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    collection = await get_asset_collection(list_assets[0]).collection
    print(collection)

    try:
        image_NFT = await get_asset_image(list_assets[0]).image
    except Exception as e:
        image_NFT=""
        print(f"Error: {e}")

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user,datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]

        recipient = user_wallet

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_username+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                assetsender.send_assets((asset2send), recipient)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                    registro = "The send NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                else:
                    await updateData(user_data, datatable)
                    registro = "Hi "+user_username+"! I just sent you a special gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:

            #assetsender.send_assets((asset2send), recipient)
            send_transaction = assetsender.send_assets((asset2send), recipient)
            print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
            if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                registro = "The send NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
            else:
                await updateData(user_data, datatable)
                registro = "Hi "+user_username+"! I just sent you a special gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Apresentas as estatísiticas e informações do usuário EXOTICKITTYZ
async def user_stats_exotic(name, datatable):
    user_name = str(name).lower()
    registro = "Hi "+user_name

    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_vip=user_data[9]
        user_love=user_data[15]
        user_acum_love=user_data[16]


        user_daily_reward = round(0.1,4)

        tokens = str(round(user_skart,4))
        acum_tokens = str(round(user_acum_skart,4))

        registro = "😊 <b>User:</b> "+user_name
        registro = registro +"\n👝 <b>Wallet:</b> "+user_wallet
        if user_passholder=="Y":
            registro = registro +"\n🎨 <b>Pass holder:</b> ✅"
            minimum_skart_per_message = round(0.01,4)
        else:
            registro = registro +"\n🎨 <b>Pass holder:</b> ❌"
            minimum_skart_per_message = round(0.00,4)

        registro = registro +"\n❤️ <b>LOVE:</b> "+str(round(user_love,4))
        registro = registro +"\n💰 <b>Balance:</b> "+tokens+" SKArt"
        registro = registro +"\n💰 <b>Total received so far:</b> "+acum_tokens+" SKArt"
        registro = registro +"\n✍️ <b>Valid Messages:</b> "+ str(user_messages_sent)

        if user_passholder=="Y":
            registro = registro +"\n⛏ <b>Mining power: "+str(minimum_skart_per_message)+" SKArt per valid message</b>"
            registro = registro +"\n💰 <b>Daily /reward : </b>"+str(user_daily_reward)+" SKArt"
        else:
            registro = registro +"\n<b>Get you Pass and earn daily "+str(user_daily_reward)+" SKArt tokens /reward</b>"

        registro = registro +"\n \n<i>Use the /skhelp command to know how to use your SKArt tokens and check other available commands.</i>"

    else:
        registro = "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax wallet.wam </b> command."

    return registro



###################################################################################
#
# Aqui serão incluídos apenas as funções a serem usadas pela coleção DOCTORDOOM
#
###################################################################################

# Envia um NFT para o membro do grupo doctordoom
async def claim_doctodoom(name):
    user_name = str(name).lower()
    dest_user = user_name
    datatable = "doctordoom"

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.

    # ByJurassic Collection
    private_key = constants.PRIVATE_KEY_DOCTORDOOM12
    collection = "doomsworksv1"
    collection_wallet = "doctordoom12"
    schema_NFT = "doomgen1"
    template_NFT = "759157"
    image_NFT = "https://atomichub-ipfs.com/ipfs/QmWH9gNEU3hzkMiuuTpEz1TjdS2gLH2nkuBGDqsKG65BLd"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=byjurassicfx&owner=byjurassic23&page=1&limit=500&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?collection_name=doomsworksv1&owner=doctordoom12&page=1&limit=500&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?collection_name=doomsworksv1&owner=doctordoom12&page=1&limit=500&order=desc&sort=asset_id"

    try:
        response = requests.head(image_NFT, timeout=5)
        # Se o status não for 200 (OK), usamos a imagem local
        if response.status_code != 200:
            image_NFT = "generic_NFT.png"
    except Exception:
        # Caso ocorra erro de conexão, timeout ou DNS
        image_NFT = "generic_NFT.png"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        schema_name = asset['schema']['schema_name']
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    #print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    #image_asset = await get_asset_image(list_assets[0])

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]


        recipient = user_wallet

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_name+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                if user_claimed>0:
                    registro = "Hi "+ user_name+"! You have already received your gift."
                else:

                    #assetsender.send_assets((asset2send), recipient)
                    send_transaction = assetsender.send_assets((asset2send), recipient)
                    print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                    if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                        registro = "The NFT claim transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                    else:
                        await updateData(user_data, datatable)
                        #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                        registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:
            if user_claimed>0:
                registro = "Hi "+ user_name+"! You have already received your gift."
            else:

                #assetsender.send_assets((asset2send), recipient)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                    registro = "The NFT claim transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                else:
                    await updateData(user_data, datatable)
                    #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                    registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Envia um NFT existente na wallet doctordoom12
async def send_doctordoom(name, text):
    user_name = str(name).lower()
    if text=="/send" or text=="/send@mr_sketchbot":
        return "Hi "+user_name+"\n<i>Enter the username to whom you want to send an NFT as a gift.</i> \nYou can send a NFT with the <b>/send</b> <i>@username</i> command."
    else:
        command, dest_user = text.split()
        dest_user = dest_user.lower()

    datatable = "doctordoom"

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.


    # Valerioworld Collection
    private_key = constants.PRIVATE_KEY_DOCTORDOOM12
    #collection = "justjanicejm"
    collection_wallet = "doctordoom12"
    #schema_NFT = "sugarqueeny"
    #template_NFT = "734670"
    #image_NFT = "https://atomichub-ipfs.com/ipfs/QmcaK1agSqSZ6z1HJ2Bp6Db71BRwFe1tZPMUrs3WkWkDT3"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?owner=doctordoom12&page=1&limit=100&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?owner=doctordoom12&page=1&limit=100&order=desc&sort=asset_id"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET
    # LEMBRAR DE COMENTAR A OPÇÃO QUE NÃO SERÁ UTILIZADA

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    #print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    collection = await get_asset_collection(list_assets[0])
    print(collection)

    try:
        image_NFT = await get_asset_image(list_assets[0])
    except Exception as e:
        image_NFT=""
        print(f"Error: {e}")

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user,datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]

        recipient = user_wallet

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_username+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                assetsender.send_assets((asset2send), recipient)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                    registro = "The send NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                else:
                    await updateData(user_data, datatable)
                    registro = "Hi "+user_username+"! I just sent you a special gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:

            #assetsender.send_assets((asset2send), recipient)
            send_transaction = assetsender.send_assets((asset2send), recipient)
            print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
            if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                registro = "The send NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
            else:
                await updateData(user_data, datatable)
                registro = "Hi "+user_username+"! I just sent you a special gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Apresentas as estatísiticas e informações do usuário DOCTORDOOM
async def user_stats_doctordoom(name, datatable):
    user_name = str(name).lower()
    registro = "Hi "+user_name

    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_vip=user_data[9]
        user_love=user_data[15]
        user_acum_love=user_data[16]


        user_daily_reward = round(0.1,4)

        tokens = str(round(user_skart,4))
        acum_tokens = str(round(user_acum_skart,4))

        registro = "😊 <b>User:</b> "+user_name
        registro = registro +"\n👝 <b>Wallet:</b> "+user_wallet
        if user_passholder=="Y":
            registro = registro +"\n🎨 <b>Pass holder:</b> ✅"
            minimum_skart_per_message = round(0.01,4)
        else:
            registro = registro +"\n🎨 <b>Pass holder:</b> ❌"
            minimum_skart_per_message = round(0.00,4)

        registro = registro +"\n❤️ <b>LOVE:</b> "+str(round(user_love,4))
        registro = registro +"\n💰 <b>Balance:</b> "+tokens+" SKArt"
        registro = registro +"\n💰 <b>Total received so far:</b> "+acum_tokens+" SKArt"
        registro = registro +"\n✍️ <b>Valid Messages:</b> "+ str(user_messages_sent)

        if user_passholder=="Y":
            registro = registro +"\n⛏ <b>Mining power: "+str(minimum_skart_per_message)+" SKArt per valid message</b>"
            registro = registro +"\n💰 <b>Daily /reward : </b>"+str(user_daily_reward)+" SKArt"
        else:
            registro = registro +"\n<b>Get you Pass and earn daily "+str(user_daily_reward)+" SKArt tokens /reward</b>"

        registro = registro +"\n \n<i>Use the /skhelp command to know how to use your SKArt tokens and check other available commands.</i>"

    else:
        registro = "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax wallet.wam </b> command."

    return registro



###################################################################################
#
# Aqui serão incluídos apenas as funções a serem usadas pela coleção UNDERGROUND
#
###################################################################################

# Envia um NFT para o membro do grupo underground
async def claim_underground(name):
    user_name = str(name).lower()
    dest_user = user_name
    datatable = "doctordoom"

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.

    # ByJurassic Collection
    private_key = constants.PRIVATE_KEY_DOCTORDOOM12
    collection = "doomsworksv1"
    collection_wallet = "doctordoom12"
    schema_NFT = "doomgen1"
    template_NFT = "759157"
    image_NFT = "https://atomichub-ipfs.com/ipfs/QmWH9gNEU3hzkMiuuTpEz1TjdS2gLH2nkuBGDqsKG65BLd"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=byjurassicfx&owner=byjurassic23&page=1&limit=500&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?collection_name=doomsworksv1&owner=doctordoom12&page=1&limit=500&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?collection_name=doomsworksv1&owner=doctordoom12&page=1&limit=500&order=desc&sort=asset_id"

    try:
        response = requests.head(image_NFT, timeout=5)
        # Se o status não for 200 (OK), usamos a imagem local
        if response.status_code != 200:
            image_NFT = "generic_NFT.png"
    except Exception:
        # Caso ocorra erro de conexão, timeout ou DNS
        image_NFT = "generic_NFT.png"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        schema_name = asset['schema']['schema_name']
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    #print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    #image_asset = await get_asset_image(list_assets[0])

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]


        recipient = user_wallet

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_name+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                if user_claimed>0:
                    registro = "Hi "+ user_name+"! You have already received your gift."
                else:

                    #assetsender.send_assets((asset2send), recipient)
                    send_transaction = assetsender.send_assets((asset2send), recipient)
                    print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                    if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                        registro = "The NFT claim transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                    else:
                        await updateData(user_data, datatable)
                        #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                        registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:
            if user_claimed>0:
                registro = "Hi "+ user_name+"! You have already received your gift."
            else:

                #assetsender.send_assets((asset2send), recipient)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                    registro = "The NFT claim transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                else:
                    await updateData(user_data, datatable)
                    #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                    registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Envia um NFT existente na wallet underground
async def send_underground(name, text):
    user_name = str(name).lower()
    if text=="/send" or text=="/send@mr_sketchbot":
        return "Hi "+user_name+"\n<i>Enter the username to whom you want to send an NFT as a gift.</i> \nYou can send a NFT with the <b>/send</b> <i>@username</i> command."
    else:
        command, dest_user = text.split()
        dest_user = dest_user.lower()

    datatable = "doctordoom"

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.


    # Valerioworld Collection
    private_key = constants.PRIVATE_KEY_DOCTORDOOM12
    #collection = "justjanicejm"
    collection_wallet = "doctordoom12"
    #schema_NFT = "sugarqueeny"
    #template_NFT = "734670"
    #image_NFT = "https://atomichub-ipfs.com/ipfs/QmcaK1agSqSZ6z1HJ2Bp6Db71BRwFe1tZPMUrs3WkWkDT3"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?owner=doctordoom12&page=1&limit=100&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?owner=doctordoom12&page=1&limit=100&order=desc&sort=asset_id"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET
    # LEMBRAR DE COMENTAR A OPÇÃO QUE NÃO SERÁ UTILIZADA

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    #print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    collection = await get_asset_collection(list_assets[0])
    print(collection)

    try:
        image_NFT = await get_asset_image(list_assets[0])
    except Exception as e:
        image_NFT=""
        print(f"Error: {e}")

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user,datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]

        recipient = user_wallet

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_username+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                assetsender.send_assets((asset2send), recipient)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                    registro = "The send NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                else:
                    await updateData(user_data, datatable)
                    registro = "Hi "+user_username+"! I just sent you a special gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:

            #assetsender.send_assets((asset2send), recipient)
            send_transaction = assetsender.send_assets((asset2send), recipient)
            print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
            if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                registro = "The send NFT transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
            else:
                await updateData(user_data, datatable)
                registro = "Hi "+user_username+"! I just sent you a special gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Sorteia um NFT para o grupo Underground Uprising
async def raffle_underground(username):
    dest_user = str(username).lower()
    datatable = "whitelist"

    # JustJanice Collection
    private_key = constants.PRIVATE_KEY_UNDERGROUNDD
    #collection = "justjanicejm"
    collection_wallet = "undergroundd"
    #schema_NFT = "sugarqueeny"
    #template_NFT = "734670"
    #image_NFT = "https://atomichub-ipfs.com/ipfs/QmcaK1agSqSZ6z1HJ2Bp6Db71BRwFe1tZPMUrs3WkWkDT3"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?owner=undergroundd&page=1&limit=100&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?owner=undergroundd&page=1&limit=100&order=desc&sort=asset_id"

    passholdersonly = "N"

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        schema_name = asset['schema']['schema_name']
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    collection = await get_asset_collection(list_assets[0])
    print(collection)

    try:
        image_asset = await get_asset_image(list_assets[0])
    except Exception as e:
        image_asset=""
        print(f"Error: {e}")

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]

        recipient = user_wallet

        # Send assets with given asset ID to the given wallet
        print("Sending asset ID: ", asset2send[0], " to: ",dest_user)
        #assetsender.send_assets((asset2send), recipient)
        #send_transaction = assetsender.send_assets((asset2send), recipient)
        try:
            send_transaction = await send_nft_wax(
                private_key=private_key,
                asset_id=asset2send[0],
                recipient_wax_address=recipient,
                sender_wax_address=collection_wallet
            )
            print("Transação enviada com sucesso!")
            print(f"ID da transação: {send_transaction['transaction_id']}")
            registro = "Wow! "+dest_user+" just received a special gift."+"\nTransaction ID: https://waxblock.io/transaction/"+f"{send_transaction['transaction_id']}"
        except Exception as e:
            print(f"Erro ao enviar o NFT: {str(e)}")
            registro = "The NFT raffle transaction failed. Please check the "+str(collection_wallet)+" wallet resources."

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Apresentas as estatísiticas e informações do usuário underground
async def user_stats_underground(name, datatable):
    user_name = str(name).lower()
    registro = "Hi "+user_name

    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_vip=user_data[9]
        user_love=user_data[15]
        user_acum_love=user_data[16]


        user_daily_reward = round(0.1,4)

        tokens = str(round(user_skart,4))
        acum_tokens = str(round(user_acum_skart,4))

        registro = "😊 <b>User:</b> "+user_name
        registro = registro +"\n👝 <b>Wallet:</b> "+user_wallet
        if user_passholder=="Y":
            registro = registro +"\n🎨 <b>Pass holder:</b> ✅"
            minimum_skart_per_message = round(0.01,4)
        else:
            registro = registro +"\n🎨 <b>Pass holder:</b> ❌"
            minimum_skart_per_message = round(0.00,4)

        registro = registro +"\n❤️ <b>LOVE:</b> "+str(round(user_love,4))
        registro = registro +"\n💰 <b>Balance:</b> "+tokens+" SKArt"
        registro = registro +"\n💰 <b>Total received so far:</b> "+acum_tokens+" SKArt"
        registro = registro +"\n✍️ <b>Valid Messages:</b> "+ str(user_messages_sent)

        if user_passholder=="Y":
            registro = registro +"\n⛏ <b>Mining power: "+str(minimum_skart_per_message)+" SKArt per valid message</b>"
            registro = registro +"\n💰 <b>Daily /reward : </b>"+str(user_daily_reward)+" SKArt"
        else:
            registro = registro +"\n<b>Get you Pass and earn daily "+str(user_daily_reward)+" SKArt tokens /reward</b>"

        registro = registro +"\n \n<i>Use the /skhelp command to know how to use your SKArt tokens and check other available commands.</i>"

    else:
        registro = "Hi "+ user_name+"! Please, whitelist your wax wallet with <b>/wax wallet.wam </b> command."

    return registro



###################################################################################
#
# Aqui serão incluídos apenas as funções a serem usadas pela coleção JustJanice
#
###################################################################################

# Envia um NFT para o membro do grupo Smelly Koala Clan. O NFT é gerado a partir da wallet sugarqueenj2
async def claim_smellykoalaclan(name):
    user_name = str(name).lower()
    dest_user = user_name
    datatable = "whitelist"

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.

    # JustJanice Collection
    private_key = constants.PRIVATE_KEY_SUGARQUEENJ2
    collection = "justjanicejm"
    collection_wallet = "sugarqueenj2"
    schema_NFT = "sugarqueeny"
    template_NFT = "734670"
    image_NFT = "https://atomichub-ipfs.com/ipfs/QmcaK1agSqSZ6z1HJ2Bp6Db71BRwFe1tZPMUrs3WkWkDT3"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?collection_name=justjanicejm&owner=sugarqueenj2&page=1&limit=500&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?collection_name=justjanicejm&owner=sugarqueenj2&page=1&limit=500&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?collection_name=justjanicejm&owner=sugarqueenj2&page=1&limit=500&order=desc&sort=asset_id"

    try:
        response = requests.head(image_NFT, timeout=5)
        # Se o status não for 200 (OK), usamos a imagem local
        if response.status_code != 200:
            image_NFT = "generic_NFT.png"
    except Exception:
        # Caso ocorra erro de conexão, timeout ou DNS
        image_NFT = "generic_NFT.png"



    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        schema_name = asset['schema']['schema_name']
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    #print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    #image_asset = await get_asset_image(list_assets[0])

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]

        recipient = user_wallet

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_name+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                if user_claimed>0:
                    registro = "Hi "+ user_name+"! You have already received your gift."
                else:
                    #assetsender.send_assets((asset2send), recipient)
                    send_transaction = assetsender.send_assets((asset2send), recipient)
                    print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                    if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                        registro = "The NFT claim transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                    else:
                        await updateData(user_data, datatable)
                        #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                        registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:
            if user_claimed>0:
                registro = "Hi "+ user_name+"! You have already received your gift."
            else:
                #assetsender.send_assets((asset2send), recipient)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                    registro = "The NFT claim transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                else:
                    await updateData(user_data, datatable)
                    #registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT
                    registro = "Hi "+user_name+"! I just sent your gift to "+user_wallet+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro

# Sorteia um NFT para o grupo Smelly Koala Clan
async def raffle_smellykoalaclan(username):
    dest_user = str(username).lower()
    datatable = "whitelist"

    # JustJanice Collection
    private_key = constants.PRIVATE_KEY_SUGARQUEENJ2
    #collection = "justjanicejm"
    collection_wallet = "sugarqueenj2"
    #schema_NFT = "sugarqueeny"
    #template_NFT = "734670"
    #image_NFT = "https://atomichub-ipfs.com/ipfs/QmcaK1agSqSZ6z1HJ2Bp6Db71BRwFe1tZPMUrs3WkWkDT3"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"

    passholdersonly = "N"

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        schema_name = asset['schema']['schema_name']
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    collection = await get_asset_collection(list_assets[0])
    print(collection)

    try:
        image_asset = await get_asset_image(list_assets[0])
    except Exception as e:
        image_asset=""
        print(f"Error: {e}")

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]

        recipient = user_wallet

        # Send assets with given asset ID to the given wallet
        print("Sending asset ID: ", asset2send[0], " to: ",dest_user)
        #assetsender.send_assets((asset2send), recipient)
        #send_transaction = assetsender.send_assets((asset2send), recipient)
        try:
            send_transaction = await send_nft_wax(
                private_key=private_key,
                asset_id=asset2send[0],
                recipient_wax_address=recipient,
                sender_wax_address=collection_wallet
            )
            print("Transação enviada com sucesso!")
            print(f"ID da transação: {send_transaction['transaction_id']}")
            registro = "Wow! "+dest_user+" just received a special gift.\n"+image_asset+"\nTransaction ID: https://waxblock.io/transaction/"+f"{send_transaction['transaction_id']}"
        except Exception as e:
            print(f"Erro ao enviar o NFT: {str(e)}")
            registro = "The NFT raffle transaction failed. Please check the "+str(collection_wallet)+" wallet resources."

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro
'''

async def raffle_smellykoalaclan(username):
    dest_user = str(username).lower()
    # Dados fixos
    collection_wallet = "sugarqueenj2"
    private_key = constants.PRIVATE_KEY_SUGARQUEENJ2
    datatable = "whitelist"
    api_url = "https://wax.greymass.com"  # endpoint RPC confiável
    atomic_url = f"https://atomic.hivebp.io/atomicassets/v1/assets?owner={collection_wallet}&page=1&limit=100&order=desc&sort=asset_id"

    # Cliente e chave para assinar
    client = Client(api_url, keys=[private_key])

    # Consulta os NFTs disponíveis na carteira da coleção
    response = await httpx_client.get(atomic_url)
    if response.status_code != 200:
        return "🤖 It seems that the gift chest is empty."

    data = response.json()
    assets = data.get("data", [])

    if not assets:
        return "🤖 It seems that the gift chest is empty."

    # Escolhe um NFT aleatoriamente
    asset_ids = [asset['asset_id'] for asset in assets]
    random.shuffle(asset_ids)
    chosen_asset_id = asset_ids[0]

    # Busca imagem (se existir)
    image_asset = ""
    for asset in assets:
        if asset['asset_id'] == chosen_asset_id:
            image_asset = asset.get('data', {}).get('img', "")
            if image_asset:
                image_asset = f"https://ipfs.io/ipfs/{image_asset}"
            break

    # Busca dados do usuário
    user_data = await getData(dest_user, datatable)
    if not user_data:
        return f"{dest_user} doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam</b> command."

    recipient = user_data[2]

    # Monta e envia transação com pyntelope
    try:
        action = pyntelope.Action(
            account="atomicassets",
            name="transfer",
            authorization=[Authorization(actor=collection_wallet, permission="active")],
            data={
                "from": collection_wallet,
                "to": recipient,
                "asset_ids": [int(chosen_asset_id)],
                "memo": "🎁 Gift from Smelly Koala Clan!"
            }
        )

        raw_transaction = pyntelope.Transaction(actions=[action])

        net = pyntelope.Net(host="https://wax.greymass.com")
        linked_transaction = raw_transaction.link(net=net)

        key = constants.PRIVATE_KEY_SUGARQUEENJ2
        signed_transaction = linked_transaction.sign(key=key)

        resp = signed_transaction.send()

        trx_id = "https://waxblock.io/transaction/"+resp["transaction_id"]


        registro = f"Wow! {dest_user} just received a special gift.\n{image_asset}\nTransaction ID: https://waxblock.io/transaction/{trx_id}"
        print("Transação enviada com sucesso!", registro)
        return registro

    except Exception as e:
        print(f"Erro ao enviar NFT: {e}")
        return f"The NFT raffle transaction failed. Please check the {collection_wallet} wallet resources."
'''

# Envia um NFT existente na wallet sugarqueenj2
async def send_smellykoalaclan(name, text):
    user_name = str(name).lower()
    if text=="/send" or text=="/send@mr_sketchbot":
        return "Hi "+user_name+"\n<i>Enter the username to whom you want to send an NFT as a gift.</i> \nYou can send a NFT with the <b>/send</b> <i>@username</i> command."
    else:
        command, dest_user = text.split()
        dest_user = dest_user.lower()

    datatable = "whitelist"

    # PARAMETROS DAS COLEÇÕES QUE PODERM USAR O COMANDO CLAIM.


    # JustJanice Collection
    private_key = constants.PRIVATE_KEY_SUGARQUEENJ2
    #collection = "justjanicejm"
    collection_wallet = "sugarqueenj2"
    #schema_NFT = "sugarqueeny"
    #template_NFT = "734670"
    #image_NFT = "https://atomichub-ipfs.com/ipfs/QmcaK1agSqSZ6z1HJ2Bp6Db71BRwFe1tZPMUrs3WkWkDT3"
    #url = "https://wax.api.atomicassets.io/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"
    url = f"{API_BASE_URL}/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"
    #url = "https://wax.eosusa.io/atomicassets/v1/assets?owner=sugarqueenj2&page=1&limit=100&order=desc&sort=asset_id"

    passholdersonly = "N"

    # OPÇÃO 01 - ESTE CÓDIGO SERVE PARA USAR O COMANDO CLAIM ENVIANDO NFTs QUE JÁ ESTÃO EM UMA WAX WALLET
    # LEMBRAR DE COMENTAR A OPÇÃO QUE NÃO SERÁ UTILIZADA

    # Send a GET request to the API endpoint
    response = await httpx_client.get(url)

    # Check if the request was successful (status code 200)
    if response.status_code == 200:
        data = response.json()
    else:
        return "🤖 It seems that the gift chest is empty."
   # Extract template_id and assets from the parsed data
    assets = data['data']
    total_assets=0
    list_assets = []
    asset2send = []
    for asset in assets:
        asset_id = str(asset['asset_id'])
        total_assets = total_assets + 1
        #print("Asset ID:", asset_id)
        #print("Schema:", schema_name)
        list_assets.append(asset_id)
    print("Total Assets", str(total_assets))
    if total_assets==0:
        return "🤖 It seems that the gift chest is empty."
    # Embaralha a lista de templates e seleciona o template a ser enviado
    random.shuffle(list_assets)
    asset2send.append(list_assets[0])
    collection = await get_asset_collection(list_assets[0])
    print(collection)

    try:
        image_NFT = await get_asset_image(list_assets[0])
    except Exception as e:
        image_NFT=""
        print(f"Template image error: {e}")

    # Create object
    assetsender = AssetSender(collection, collection_wallet, private_key)

    user_data = await getData(dest_user, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]

        recipient = user_wallet

        if passholdersonly == "Y":

            if user_passholder=="N" or user_passholder==None:

                registro = "Hi "+ user_name+"! For now this giveaway is only for pass holders. Soon we will have some public giveaways.\nIf you are a pass holder, please try to resync your wax wallet with the <b>/wax</b> <i>wallet.wam</i> command."

            else:

                # Send assets with given asset ID to the given wallet
                print("Pass holder. enviando asset ID: ", asset2send)
                print(image_NFT)
                #assetsender.send_assets((asset2send), user_wallet)
                send_transaction = assetsender.send_assets((asset2send), recipient)
                print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
                if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                    registro = user_name+" the transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
                else:
                    await updateData(user_data, datatable)
                    registro = user_name+" just sent a special gift to "+recipient+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

        else:

            #assetsender.send_assets((asset2send), recipient)
            # Send assets with given asset ID to the given wallet
            print("Não Pass holder. enviando asset ID: ", asset2send)
            print(image_NFT)
            #assetsender.send_assets((asset2send), user_wallet)
            send_transaction = assetsender.send_assets((asset2send), recipient)
            print("Transaction ID: https://waxblock.io/transaction/"+str(send_transaction[1]))
            if str(send_transaction[1])=="https://waxblock.io/transaction/False":
                registro = user_name+" the transaction failed. Please check the "+str(collection_wallet)+" wallet resources."
            else:
                await updateData(user_data, datatable)
                registro = user_name+" just sent a special gift to "+recipient+" wallet.\n"+image_NFT+"\nTransaction ID: https://waxblock.io/transaction/"+str(send_transaction[1])

    else:
        registro = dest_user+" doesn't have a valid wax wallet! Please, ask him/her to whitelist a wax wallet with <b>/wax wallet.wam </b> command."

    return registro



###################################################################################
#
# Funções para manipulação do banco de dados
#
###################################################################################

async def send_nft_wax(private_key, asset_id, recipient_wax_address, sender_wax_address):
    """
    Envia um NFT de uma wallet WAX para outra usando a biblioteca pyntelope.

    Parâmetros:
        private_key (str): Chave privada da wallet WAX de origem
        asset_id (str): ID do asset (NFT) a ser enviado
        recipient_wax_address (str): Endereço WAX do destinatário
        sender_wax_address (str): Endereço WAX do remetente
    """
    print("Passo 1: Configurando a rede...")
    net = pyntelope.Net(host="https://wax.greymass.com")

    print("Passo 2: Criando os dados da ação...")
    data = [
        pyntelope.Data(name="from", value=pyntelope.types.Name(sender_wax_address)),
        pyntelope.Data(name="to", value=pyntelope.types.Name(recipient_wax_address)),
        pyntelope.Data(
            name="asset_ids",
            value=pyntelope.types.Array(
                type_=pyntelope.types.Uint64,
                values=[pyntelope.types.Uint64(int(asset_id))]  # Convertendo para Uint64 explicitamente
            )
        ),
        pyntelope.Data(name="memo", value=pyntelope.types.String("Transferencia de NFT")),
    ]

    print("Passo 3: Criando a ação...")
    action = pyntelope.Action(
        account="atomicassets",
        name="transfer",
        data=data,
        authorization=[pyntelope.Authorization(actor=sender_wax_address, permission="active")]
    )

    print("Passo 4: Criando a transação...")
    transaction = pyntelope.Transaction(actions=[action])

    print("Passo 5: Vinculando a transação à rede...")
    linked_transaction = transaction.link(net=net)

    print("Passo 6: Assinando a transação...")
    signed_transaction = linked_transaction.sign(key=private_key)

    print("Passo 7: Enviando a transação...")
    response = signed_transaction.send()

    return response

async def send_nft_wax(private_key, asset_id, recipient_wax_address, sender_wax_address):
    """
    Envia um NFT de uma wallet WAX para outra usando a biblioteca pyntelope.

    Parâmetros:
        private_key (str): Chave privada da wallet WAX de origem
        asset_id (str): ID do asset (NFT) a ser enviado
        recipient_wax_address (str): Endereço WAX do destinatário
        sender_wax_address (str): Endereço WAX do remetente
    """
    print("Passo 1: Configurando a rede...")
    net = pyntelope.Net(host="https://wax.greymass.com")

    print("Passo 2: Criando os dados da ação...")
    data = [
        pyntelope.Data(name="from", value=pyntelope.types.Name(sender_wax_address)),
        pyntelope.Data(name="to", value=pyntelope.types.Name(recipient_wax_address)),
        pyntelope.Data(
            name="asset_ids",
            value=pyntelope.types.Array(
                type_=pyntelope.types.Uint64,
                values=[pyntelope.types.Uint64(int(asset_id))]  # Convertendo para Uint64 explicitamente
            )
        ),
        pyntelope.Data(name="memo", value=pyntelope.types.String("Transferencia de NFT")),
    ]

    print("Passo 3: Criando a ação...")
    action = pyntelope.Action(
        account="atomicassets",
        name="transfer",
        data=data,
        authorization=[pyntelope.Authorization(actor=sender_wax_address, permission="active")]
    )

    print("Passo 4: Criando a transação...")
    transaction = pyntelope.Transaction(actions=[action])

    print("Passo 5: Vinculando a transação à rede...")
    linked_transaction = transaction.link(net=net)

    print("Passo 6: Assinando a transação...")
    signed_transaction = linked_transaction.sign(key=private_key)

    print("Passo 7: Enviando a transação...")
    response = signed_transaction.send()

    return response

async def getTotalMessages():

    #conecta com o banco de dados MySQL
    connection = await db.get_pool().acquire()

    cursor = await connection.cursor()
    # Localiza o registro do usuário
    sql = "SELECT SUM(messages_sent) AS total FROM `sketchbot`.`whitelist`"
    await cursor.execute(sql)
    results = await cursor.fetchall()
    total = int(results[0][0])
    return(total)

# Recupera dados do usuário
async def getData(user_name, collection, wallet="Empty"):
    if collection=="exotickittyz":
        collection_table = "exotickittyz"
    elif collection=="doctordoom":
        collection_table = "doctordoom"
    else:
        collection_table = "whitelist"
    data=[]

    #conecta com o banco de dados MySQL
    connection = await db.get_pool().acquire()

    cursor = await connection.cursor()
    # Localiza o registro do usuário

    sql = "SELECT * FROM "+collection_table+" WHERE username='"+user_name+"'"
    await cursor.execute(sql)
    results = await cursor.fetchall()

    if len(results)>0:

        row = results[0]
        db_id, db_username, db_wallet, db_passholder, db_skart, db_claimed, db_next_token_claim, db_messages_sent, db_acum_skart, db_is_vip, db_id_telegram, db_password_game, db_attempts, db_victories, db_next_game, db_love, db_acum_love = row

        data.append(db_id)
        data.append(db_username)
        data.append(db_wallet)
        data.append(db_passholder)
        data.append(float(db_skart))
        data.append(db_claimed)
        data.append(db_next_token_claim)
        data.append(db_messages_sent)
        data.append(float(db_acum_skart))
        data.append(db_is_vip)
        data.append(db_id_telegram)
        data.append(db_password_game)
        data.append(db_attempts)
        data.append(db_victories)
        data.append(db_next_game)
        data.append(float(db_love))
        data.append(float(db_acum_love))

    else:
        user_wallet = wallet
        # Replace the informations "wallet", "collection" and "schema".
        is_Community = await locate_Community_Pass(user_wallet)
        my_SmellyClan = await get_assets(user_wallet,"justjanicejm","sugarqueeny",template_SmellyClan)
        my_ExoticKitties = await get_assets(user_wallet,"exotickittyz","membership",template_ExoticKittyz)
        my_DoctorDoom = await get_assets(user_wallet,"doomsworksv1","hammers",template_DoctorDoom)


        if is_Community:
            my_Community=1
        else:
            my_Community=0

        total_passes = my_Community+len(my_SmellyClan)+len(my_ExoticKitties)+len(my_DoctorDoom)
        #total_passes = my_Community

        if total_passes>0:
            ispassholder="Y"
        else:
            ispassholder="N"

        user_id=0
        user_skart=float(0)
        user_claimed=0
        user_next_token_claim=datetime.now()
        user_messages_sent=0
        user_acum_skart=float(0)
        user_vip="N"
        user_id_telegram="0000"
        user_password_game=await create_password()
        user_attempts=0
        user_victories=0
        user_next_game = datetime.now()
        user_love=float(0)
        user_acum_love=float(0)

        data.append(0)
        data.append(user_name)
        data.append(user_wallet)
        data.append(ispassholder)
        data.append(user_skart)
        data.append(user_claimed)
        data.append(user_next_token_claim)
        data.append(user_messages_sent)
        data.append(user_acum_skart)
        data.append(user_vip)
        data.append(user_id_telegram)
        data.append(user_password_game)
        data.append(user_attempts)
        data.append(user_victories)
        data.append(user_next_game)
        data.append(user_love)
        data.append(user_acum_love)


    # Fecha conexão com banco de dados
    await cursor.close()
    db.get_pool().release(connection)

    #print(len(data))
    #for dado in data:
    #    print(dado)

    return data

# Atualiza dados do usuário
async def updateData(user_data, collection):

    if collection=="exotickittyz":
        collection_table = "exotickittyz"
    elif collection=="doctordoom":
        collection_table = "doctordoom"
    else:
        collection_table = "whitelist"

    user_id=user_data[0]
    user_username=user_data[1]
    user_wallet=user_data[2]
    user_passholder=user_data[3]
    user_skart=float(user_data[4])
    user_claimed=user_data[5]
    user_next_token_claim=user_data[6]
    user_messages_sent=user_data[7]
    user_acum_skart=float(user_data[8])
    user_vip=user_data[9]
    user_id_telegram=user_data[10]
    user_password_game=user_data[11]
    user_attempts=user_data[12]
    user_victories=user_data[13]
    user_next_game=user_data[14]
    user_love=user_data[15]
    user_acum_love=user_data[16]

    #conecta com o banco de dados MySQL
    connection = await db.get_pool().acquire()

    cursor = await connection.cursor()
    # Localiza o registro do usuário
    sql = "SELECT * FROM "+collection_table+" WHERE username='"+user_username+"'"
    await cursor.execute(sql)
    results = await cursor.fetchall()

    if len(results)>0:

        row = results[0]
        db_id, db_username, db_wallet, db_passholder, db_skart, db_claimed, db_next_token_claim, db_messages_sent, db_acum_skart, db_is_vip, db_id_telegram, db_password_game, db_attempts, db_victories, db_next_game, db_love, db_acum_love = row

        if db_wallet != user_wallet:
            return "Hi "+user_username+" ! You already have a different wax wallet in use! For security reasons only administrators can change wallets."
        else:
            sql = "UPDATE "+collection_table+" SET username = %s, wallet = %s, passholder=%s, skart=%s, claimed = %s, next_token_claim = %s, messages_sent = %s, acum_skart = %s, is_vip = %s, id_telegram = %s, password_game = %s, attempts = %s, victories = %s, next_game = %s, love = %s, acum_love = %s WHERE id = %s"
            #data = (user_username, user_wallet, user_passholder, user_skart, user_claimed, user_next_token_claim, user_messages_sent, user_acum_skart, user_vip, user_id)
            data = (db_username, db_wallet, user_passholder, user_skart, user_claimed, user_next_token_claim, user_messages_sent, user_acum_skart, user_vip, user_id_telegram, user_password_game, user_attempts, user_victories, user_next_game, user_love, user_acum_love, db_id)

            # print(db_username, db_wallet, user_passholder, user_skart, user_claimed, user_next_token_claim, user_messages_sent, user_acum_skart, user_vip, db_id)

            await cursor.execute(sql, data)
            await connection.commit()
            recordsaffected = cursor.rowcount

    else:
        sql = "INSERT INTO "+collection_table+" (username, wallet, passholder, skart, claimed, next_token_claim, messages_sent, acum_skart, is_vip, id_telegram, password_game, attempts, victories, next_game, love, acum_love) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
        data = (user_username, user_wallet, user_passholder,0, 0, datetime.now(), 0, 0, user_vip, user_id_telegram, await create_password(), 0, 0, datetime.now(),0,0)
        await cursor.execute(sql, data)
        await connection.commit()

    # Fecha conexão com banco de dados
    await cursor.close()
    db.get_pool().release(connection)
    return "Hi "+user_username+" ! Your wax wallet <b>"+user_wallet+"</b> has been successfully whitelisted!"

# Mantem o registro de todos os depósitos de Skart feitos pelos usuários
# Apenas os novos assets são registrados de modo a garantir que seja adicionado ao saldo
# do usuário apenas uma vez.
async def valor_deposito(asset_id, user_wallet, template):
    db_asset = asset_id
    db_wallet = user_wallet
    if template == skart_silver:
        db_token = "SKART"
        db_value = float(5)
    elif template == skart_gold:
        db_token = "SKART"
        db_value = float(10)
    elif template == love_gold:
        db_token = "LOVE"
        db_value = float(1000)
    elif template == bag_of_love:
        db_token = "LOVE"
        db_value = float(200)

    db_deposit_date = datetime.now()

    # Connect to MySQL database
    connection = await db.get_pool().acquire()
    # Create a cursor object
    cursor = await connection.cursor()
    # Localiza o registro do usuário
    sql = "SELECT * FROM deposits WHERE asset ='"+db_asset+"'"
    await cursor.execute(sql)
    results = await cursor.fetchall()
    if len(results)<=0:
        sql = "INSERT INTO deposits (asset, wallet, token, value, deposit_date) VALUES (%s, %s, %s, %s, %s)"
        data = (db_asset, db_wallet, db_token, db_value, db_deposit_date)
        await cursor.execute(sql, data)
        await connection.commit()
        valor_deposito = float(db_value)
    else:
        valor_deposito = float(0)

    # Commit changes
    await connection.commit()

    # Close cursor and connection
    await cursor.close()
    db.get_pool().release(connection)

    return valor_deposito


# Deposita SKART Tokens na ingame wallet do user_name
async def deposit_skart(name, datatable, text):
    user_name = str(name).lower()
    if text=="/depositskart" or text=="/depositskart@mr_sketchbot":
        return "Hi "+user_name+". Please, Enter the amount of SKART tokens you want to deposit.\nEx.: <i>/depositskart 100</i>"
    else:
        command, amount = text.split()

    if amount.isnumeric():
        amount_skart = float(amount)
    else:
        amount_skart = float(10000)

    try:

        user_data = await getData(user_name, datatable)

        if len(user_data)>0:
            user_id = user_data[0]
            user_username = user_data[1]
            user_wallet = user_data[2]
            user_skart=float(user_data[4])
            user_acum_skart=float(user_data[8])
            deposit_Skart = float(0)


            #Localiza SKART Silver na wallet do usuario
            my_skart_silver = await count_Skart_Silver(user_wallet)
            skart_silver_asset_ids = [asset.get("asset_id") for asset in my_skart_silver if "asset_id" in asset]
            l=0
            num_assets_skart_silver = len(my_skart_silver)
            print("SKART Silver",num_assets_skart_silver)
            while l < num_assets_skart_silver:
                #asset_bag = str(my_bag_of_love[l])
                asset_skart_silver_id = skart_silver_asset_ids[l]
                print(asset_skart_silver_id)
                if deposit_Skart < amount_skart:
                    deposit_Skart = deposit_Skart + await valor_deposito(str(asset_skart_silver_id),user_wallet,skart_silver)
                    #print(asset[6:19])
                l=l+1

            #Localiza SKART Gold Coins na wallet do usuario
            my_skart_gold = await count_Skart_Gold(user_wallet)
            skart_gold_asset_ids = [asset.get("asset_id") for asset in my_skart_gold if "asset_id" in asset]
            k=0
            num_assets_skart_gold = len(my_skart_gold)
            print("SKART Gold",num_assets_skart_gold)

            while k < num_assets_skart_gold:

                asset_gold_id = gold_asset_ids[k]
                print(asset_skart_gold_id)
                if deposit_Skart < amount_skart:
                    deposit_Skart = deposit_Skart + await valor_deposito(str(asset_skart_gold_id),user_wallet,skart_gold)

                k=k+1

            print(user_username, "depositou",str(deposit_Skart),"SKART")

            #Atualiza ingame wallett do Usuário
            if deposit_Skart > float(0):
                user_data[4] = user_skart + deposit_Skart
                user_data[8] = user_acum_skart + deposit_Skart
                await updateData(user_data,datatable)
                status = "💰Hello "+user_username+".\nYou have successfully added <b>"+str(round(deposit_Skart,4))+" SKART</b> to your ingame wallet."
                status = status + "\n❤️ You have <b>"+str(round(user_data[4],4))+" SKART tokens to share!</b>"
            else:
                status = "⚠️Sorry "+ user_username+"!\nYou don't have tokens to add to your ingame wallet."
                status = status + "\n❤️ You have <b>"+str(round(user_data[8],4))+" SKART tokens to share!</b>"

        else:
            status = "⚠️Hi "+ user_username+"!\nPlease whitelist your wax wallet with the /wax command."

        return status

    except Exception as e:
        print(f"Error: {e}")
        status = "⚠️Error importing tokens to balance."
        return status



# Count Skart Silver
async def count_Skart_Silver(wallet):
    try:
        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={skart_silver}&limit=1000"
        #url = f"https://wax.eosusa.io/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={skart_silver}&limit=1000"

        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json()

        my_skart_silver = data["data"]

        return my_skart_silver

    except Exception as e:
        print(f"Erro: {e}")
        return "SKART Silver not found."

# Count bags of love
async def count_Skart_Gold(wallet):
    try:

        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={skart_gold}&limit=1000"
        #url = f"https://wax.eosusa.io/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={skart_gold}&limit=1000"

        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json()

        my_skart_gold_NFT = data["data"]

        return my_skart_gold_NFT

    except Exception as e:
        print(f"Erro: {e}")
        return "SKART gold NFT not found."


'''
async def deposit_skart(name, datatable):
    user_name = str(name).lower()

    try:

        user_data = await getData(user_name, datatable)

        if len(user_data)>0:
            user_id = user_data[0]
            user_username = user_data[1]
            user_wallet = user_data[2]
            user_skart=float(user_data[4])
            user_acum_skart=float(user_data[8])
            deposit_Skart = float(0)

            #Localiza Skart Silver Coins na wallet do usuario
            my_Skart_silver = await get_assets(user_wallet,"brsketchart1","duckhunt",skart_silver)
            i=0
            num_assets = len(my_Skart_silver)
            print("Skart Silver",num_assets)
            while i < num_assets:
                asset = str(my_Skart_silver[i])
                deposit_Skart = deposit_Skart + await valor_deposito(asset[6:19],user_wallet,skart_silver)
                #print(asset[6:19])
                i=i+1

            #Localiza Skart Gold Coins na wallet do usuario
            my_Skart_gold = await get_assets(user_wallet,"brsketchart1","duckhunt",skart_gold)
            j=0
            num_assets = len(my_Skart_gold)
            print("Skart Gold",num_assets)
            while j < num_assets:
                asset = str(my_Skart_gold[j])
                deposit_Skart = deposit_Skart + await valor_deposito(asset[6:19],user_wallet,skart_gold)
                #print(asset[6:19])
                j=j+1

            print(user_username, "depositou",str(deposit_Skart),"SKART")


            #Atualiza ingame wallett do Usuário
            if deposit_Skart > float(0):
                user_data[4] = user_skart + deposit_Skart
                user_data[8] = user_acum_skart + deposit_Skart
                await updateData(user_data,datatable)
                status = "💰Hello "+user_username+".\nYou have successfully added <b>"+str(round(deposit_Skart,4))+" SKART</b> to your ingame wallet."
                status = status + "\nYour ingame balance: <b>"+str(round(user_data[4],4))+" SKART</b>"
                status = status + "\nYou can stake your Skart Coins at https://waxdao.io/v2/farm/sketchartwuf"

            else:
                status = "⚠️Sorry "+ user_username+"!\nYou don't have tokens to add to your ingame wallet."
                status = status + "\nYour Telegram balance: <b>"+str(round(user_data[4],4))+" SKART</b>"

        else:
            status = "⚠️Hi "+ user_username+"!\nPlease whitelist your wax wallet with the /wax command."

        return status

    except Exception as e:
        print(f"Error: {e}")
        status = "⚠️Error importing tokens to balance."
        return status
'''


# Count bags of love
async def count_Love_Bags(wallet):
    try:

        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={bag_of_love}&limit=1000"
        #url = f"https://wax.eosusa.io/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={bag_of_love}&limit=1000"

        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json()

        my_bag_of_love = data["data"]

        return my_bag_of_love

    except Exception as e:
        print(f"Erro: {e}")
        return "Bags of LOVE not found."

# Count bags of love
async def count_Love_Gold(wallet):
    try:

        url = f"{API_BASE_URL}/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={love_gold}&limit=1000"
        #url = f"https://wax.eosusa.io/atomicassets/v1/assets?owner={wallet}&collection_name=brsketchart1&template_id={love_gold}&limit=1000"

        response = await httpx_client.get(url)
        response.raise_for_status()
        data = response.json()

        my_love_gold_NFT = data["data"]

        return my_love_gold_NFT

    except Exception as e:
        print(f"Erro: {e}")
        return "LOVE gold NFT not found."

# Deposita LOVE Tokens na ingame wallet do user_name
async def deposit_love(name, datatable, text):
    user_name = str(name).lower()
    if text=="/depositlove" or text=="/depositlove@mr_sketchbot":
        return "Hi "+user_name+". Please, Enter the amount of LOVE tokens you want to deposit.\nEx.: <i>/depositlove 1000</i>"
    else:
        command, amount = text.split()

    if amount.isnumeric():
        amount_love = float(amount)
    else:
        amount_love = float(10000)

    try:

        user_data = await getData(user_name, datatable)

        if len(user_data)>0:
            user_id = user_data[0]
            user_username = user_data[1]
            user_wallet = user_data[2]
            user_love=float(user_data[15])
            user_acum_love=float(user_data[16])
            deposit_Love = float(0)


            #Localiza Bag of LOVE na wallet do usuario
            my_bag_of_love = await count_Love_Bags(user_wallet)
            bag_asset_ids = [asset.get("asset_id") for asset in my_bag_of_love if "asset_id" in asset]
            l=0
            num_assets_bag = len(my_bag_of_love)
            print("Bag of LOVE",num_assets_bag)
            while l < num_assets_bag:
                #asset_bag = str(my_bag_of_love[l])
                asset_bag_id = bag_asset_ids[l]
                print(asset_bag_id)
                if deposit_Love < amount_love:
                    deposit_Love = deposit_Love + await valor_deposito(str(asset_bag_id),user_wallet,bag_of_love)
                    #print(asset[6:19])
                l=l+1

            #Localiza LOVE Gold Coins na wallet do usuario
            my_Love_gold = await count_Love_Gold(user_wallet)
            gold_asset_ids = [asset.get("asset_id") for asset in my_Love_gold if "asset_id" in asset]
            k=0
            num_assets_gold = len(my_Love_gold)
            print("LOVE Gold",num_assets_gold)

            while k < num_assets_gold:
                #asset = str(my_Love_gold[k])
                asset_gold_id = gold_asset_ids[k]
                #print(asset[37:15])
                print(asset_gold_id)
                if deposit_Love < amount_love:
                    deposit_Love = deposit_Love + await valor_deposito(str(asset_gold_id),user_wallet,love_gold)
                    #print(asset[6:19])
                k=k+1

            print(user_username, "depositou",str(deposit_Love),"LOVE")

            #Atualiza ingame wallett do Usuário
            if deposit_Love > float(0):
                user_data[15] = user_love + deposit_Love
                user_data[16] = user_acum_love + deposit_Love
                await updateData(user_data,datatable)
                status = "💰Hello "+user_username+".\nYou have successfully added <b>"+str(round(deposit_Love,4))+" LOVE</b> to your ingame wallet."
                status = status + "\n❤️ You have <b>"+str(round(user_data[15],4))+" LOVE tokens to share!</b>"
            else:
                status = "⚠️Sorry "+ user_username+"!\nYou don't have tokens to add to your ingame wallet."
                status = status + "\n❤️ You have <b>"+str(round(user_data[15],4))+" LOVE tokens to share!</b>"

        else:
            status = "⚠️Hi "+ user_username+"!\nPlease whitelist your wax wallet with the /wax command."

        return status

    except Exception as e:
        print(f"Error: {e}")
        status = "⚠️Error importing tokens to balance."
        return status

# Calcula o XP do usuário
async def xp_calculator(name, datatable):
    group = datatable
    user_data = await getData(name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_vip=user_data[9]
        user_love=user_data[15]
        user_acum_love=user_data[16]

        if group=="exotickittyz" or group=="doctordoom":
            user_XP = 0

        else:
            totalNFT_Collection = int(await getCollectionStats())
            totalMessages = int(await getTotalMessages())
            user_XP = 0
            user_NFT = await getTotalNFT(user_wallet)

            # XP por ser Pass Holder
            if user_passholder == "Y":
                if user_vip =="Y":
                    user_XP = user_XP + 50
                else:
                    user_XP = user_XP + 25

            # XP baseado nos assets do usuário
            if user_NFT > 0 and user_NFT <10:
                user_XP = user_XP + 0.025
            elif user_NFT >=10 and user_NFT <50:
                user_XP = user_XP + 0.125
            elif user_NFT >=50 and user_NFT <100:
                user_XP = user_XP + 0.25
            elif user_NFT >=100 and user_NFT <500:
                user_XP = user_XP + 2.5
            elif user_NFT >=500 and user_NFT <1000:
                user_XP = user_XP + 12.5
            elif user_NFT >=1000:
                user_XP = user_XP + 25

            # XP baseado na participação em chats
            user_XP = user_XP + (user_messages_sent/totalMessages)*25

    return user_XP

###################################################################################
#
# Funções para o jogo Tic-Tac-Toe
#
###################################################################################


async def print_board(board):

    tabuleiro = "<pre>"

    for row in board:
        tabuleiro = tabuleiro + str((" | ".join(row)))
        tabuleiro = tabuleiro + str(("-" * 5))
    tabuleiro = tabuleiro + "</pre>"
    return tabuleiro

async def check_winner(board, player):
    for row in board:
        if all(s == player for s in row):
            return True
    for col in range(3):
        if all(board[row][col] == player for row in range(3)):
            return True
    if all(board[i][i] == player for i in range(3)) or all(board[i][2 - i] == player for i in range(3)):
        return True
    return False

async def is_board_full(board):
    return all(all(cell != " " for cell in row) for row in board)

async def minimax(board, depth, is_maximizing):
    if await check_winner(board, "O"):
        return 1
    if await check_winner(board, "X"):
        return -1
    if await is_board_full(board):
        return 0

    if is_maximizing:
        best_score = -float("inf")
        for i in range(3):
            for j in range(3):
                if board[i][j] == " ":
                    board[i][j] = "O"
                    score = await minimax(board, depth + 1, False)
                    board[i][j] = " "
                    best_score = max(score, best_score)
        return best_score
    else:
        best_score = float("inf")
        for i in range(3):
            for j in range(3):
                if board[i][j] == " ":
                    board[i][j] = "X"
                    score = await minimax(board, depth + 1, True)
                    board[i][j] = " "
                    best_score = min(score, best_score)
        return best_score

async def best_move(board):
    best_score = -float("inf")
    move = (0, 0)
    for i in range(3):
        for j in range(3):
            if board[i][j] == " ":
                board[i][j] = "O"
                score = await minimax(board, 0, False)
                board[i][j] = " "
                if score > best_score:
                    best_score = score
                    move = (i, j)
    return move

async def tic_tac_toe():
    board = [[" " for _ in range(3)] for _ in range(3)]
    current_player = "X"
    moves = 0
    status = ""

    while moves < 9:
        status = status + await print_board(board)
        await print_board(board)
        if current_player == "X":
            print(f"Player {current_player}, it's your turn. (Enter: line colunm)")
            try:
                row, col = map(int, input().split())
                if board[row][col] == " ":
                    board[row][col] = current_player
                    moves += 1
                    if await check_winner(board, current_player):
                        await print_board(board)
                        print(f"Congratulations, Player {current_player}! You won!")
                        return
                    current_player = "O"
                else:
                    print("This position is already occupied. Try again.")
            except (ValueError, IndexError):
                print("Invalid entry. Try again.")
        else:
            print("SketchBot is thinking about its moves...")
            row, col = await best_move(board)
            board[row][col] = current_player
            moves += 1
            if await check_winner(board, current_player):
                await print_board(board)
                print("SketchBot won!")
                return
            current_player = "X"

    await print_board(board)
    print("Empate! Nenhum jogador ganhou.")
    return status




###################################################################################
#
# Funções para o jogo Dice
#
###################################################################################

async def roll(name,datatable, value, my_bet = "0.25"):
    bet_value = float(my_bet)
    timebetweengames = timedelta(seconds=10)
    if datatable != "whitelist":
        return "This command is not valid in this group."

    user_name = str(name).lower()

    # Localiza o registro do usuário
    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_next_game=user_data[14]
        user_love=user_data[15]
        user_acum_love=user_data[16]

        if user_next_game>datetime.now():
            next_game_time = user_next_game - datetime.now()
            message = "❗️Hi "+ user_name+"! Please, wait "+str(round(next_game_time.seconds,2))+" seconds."
            return message


        if user_love<bet_value:
                message = "❗️Hi "+ user_username+"! You don't have enough balance to play."
        else:
            if value==1 or value ==3 or value==5:
                user_data[15] = float(user_love) - bet_value
                user_data[16] = float(user_acum_love) - bet_value
                message = "😮Hi "+user_username+"! You have lost "+str(round(bet_value,4))+" LOVE.\n🎨 Current Balance : <b>"+str(round(user_data[15],4))+ " LOVE</b>"
            else:
                user_data[15] = float(user_love) + bet_value
                user_data[16] = float(user_acum_love) + bet_value
                message = "🍾Hi "+user_username+"! You have won "+str(round((bet_value),4))+" LOVE.\n🎨 Current Balance : <b>"+str(round(user_data[15],4))+ " LOVE</b>"

            user_data[14] = datetime.now()+timebetweengames
            await updateData(user_data, datatable)

    return message



###################################################################################
#
# Funções para o jogo Slot Machine
#
###################################################################################

async def slot(name,datatable, value):
    bet_value = float(1)
    timebetweengames = timedelta(seconds=10)
    if datatable != "whitelist":
        return "This command is not valid in this group."

    user_name = str(name).lower()

    # Localiza o registro do usuário
    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_next_game=user_data[14]
        user_love=user_data[15]
        user_acum_love=user_data[16]

        if user_next_game>datetime.now():
            next_game_time = user_next_game - datetime.now()
            message = "❗️Hi "+ user_name+"! Please, wait "+str(round(next_game_time.seconds,2))+" seconds."
            return message

        if user_love<bet_value:
                message = "❗️Hi "+ user_username+"! You don't have enough balance to play."
        else:

            # Verifica valor do jackpot
            # conecta com o banco de dados MySQL
            connection = await db.get_pool().acquire()

            cursor = await connection.cursor()
            sql = "SELECT * FROM parameters"
            await cursor.execute(sql)
            results = await cursor.fetchall()
            row = results[0]
            db_messages, db_next_raffle, db_next_raffle_underground, db_jackpot = row

            #print(round(db_jackpot,4))

            if value==64:
                user_data[15] = float(user_love) - bet_value + float(db_jackpot)
                user_data[16] = float(user_acum_love) - bet_value + float(db_jackpot)
                message = "🍾Congratulations "+user_username+"! <b>You are the winner!</b>\n🏆 You won the jackpot : <b>"+str(round(db_jackpot,4))+ " LOVE</b>\n🎨 Your Balance : <b>"+str(round(user_data[15],4))+ " LOVE</b>"
                db_jackpot = float(0.0)
            elif value in (1, 22, 43):
                user_data[15] = float(user_love) + float(5)
                user_data[16] = float(user_acum_love) + float(5)
                message = "🍾Congratulations "+user_username+"! <b>You got three of a kind!</b>\n🏆 You won : <b>"+str(round(float(5),4))+ " LOVE</b>\n🎨 Your Balance : <b>"+str(round(user_data[15],4))+ " LOVE</b>"
                message = message + "\n🏆 Current Jackpot : <b>"+str(round(db_jackpot,4))+ " LOVE</b>"
            else:
                user_data[15] = float(user_love) - bet_value
                user_data[16] = float(user_acum_love) - bet_value
                db_jackpot = float(db_jackpot) + bet_value
                message = "😮Sorry "+user_username+"! You have lost 1 LOVE.\n🏆 Current Jackpot : <b>"+str(round(db_jackpot,4))+ " LOVE</b>\n🎨 Your Balance : <b>"+str(round(user_data[15],4))+ " LOVE</b>"

            sql = "UPDATE parameters SET messages = %s, next_raffle = %s, next_raffle_underground = %s, jackpot = %s"
            data = (db_messages, db_next_raffle, db_next_raffle_underground, db_jackpot)
            await cursor.execute(sql, data)
            await connection.commit()
            recordsaffected = cursor.rowcount

            # Fecha conexão com banco de dados
            await cursor.close()
            db.get_pool().release(connection)

            user_data[14] = datetime.now()+timebetweengames
            await updateData(user_data, datatable)

    return message


###################################################################################
#
# Funções para o jogo Target
#
###################################################################################

async def dart(name,datatable,value,my_bet="1.0"):
    bet_value = float(my_bet)
    timebetweengames = timedelta(seconds=10)
    if datatable != "whitelist":
        return "This command is not valid in this group."

    user_name = str(name).lower()

    # Localiza o registro do usuário
    user_data = await getData(user_name, datatable)

    if len(user_data)>0:
        user_id=user_data[0]
        user_username=user_data[1]
        user_wallet=user_data[2]
        user_passholder=user_data[3]
        user_skart=user_data[4]
        user_claimed=user_data[5]
        user_next_token_claim=user_data[6]
        user_messages_sent=user_data[7]
        user_acum_skart=user_data[8]
        user_next_game=user_data[14]
        user_love=user_data[15]
        user_acum_love=user_data[16]

        if user_next_game>datetime.now():
            next_game_time = user_next_game - datetime.now()
            message = "❗️Hi "+ user_name+"! Please, wait "+str(round(next_game_time.seconds,2))+" seconds."
            return message


        if user_love<bet_value:
                message = "❗️Hi "+ user_username+"! You don't have enough balance to play."
        else:
            if value==6:
                user_data[15] = float(user_love) + bet_value*float(2)
                user_data[16] = float(user_acum_love) + bet_value*float(2)
                message = "🎉You hit the bull's-eye, "+user_username+"! \nYou have won "+str(round(bet_value*float(2),4))+" LOVE.\n❤️ Current Balance : <b>"+str(round(user_data[15],4))+ " LOVE</b>"

            elif value==5:
                user_data[15] = float(user_love) + bet_value*float(1.5)
                user_data[16] = float(user_acum_love) + bet_value*float(1.5)
                message = "👏🏼Almost there, "+user_username+"! \nYou have won "+str(round(bet_value*float(1.5),4))+" LOVE.\n❤️ Current Balance : <b>"+str(round(user_data[15],4))+ " LOVE</b>"

            else:
                user_data[15] = float(user_love) - bet_value
                user_data[16] = float(user_acum_love) - bet_value
                message = "😮Bad shot "+user_username+"! You have lost "+str(round(bet_value,4))+" LOVE.\n❤️ Current Balance : <b>"+str(round(user_data[15],4))+ " LOVE</b>"


            user_data[14] = datetime.now()+timebetweengames
            await updateData(user_data, datatable)

    return message

