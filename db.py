import aiomysql
import constants

db_pool = None

async def init_pool():
    global db_pool
    db_pool = await aiomysql.create_pool(
        host=constants.DB_HOST,
        port=3306,
        user=constants.DB_USER,
        password=constants.DB_PASS,
        db=constants.DB_NAME,
        minsize=1,
        maxsize=10,
        autocommit=True
    )
    print("Database Pool initialized")

def get_pool():
    if not db_pool:
        raise Exception("Database pool not initialized. Make sure to await init_pool() on startup.")
    return db_pool
