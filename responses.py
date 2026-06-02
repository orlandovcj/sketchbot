import random

def sample_responses(input_text):
    user_message = str(input_text).lower()

    if user_message in ("hi", "hello", "good"):
        return "Hello!!! I'm Mr. Sketch Bot."
    elif "drop" in user_message:
        return "NeftyBlocks: https://neftyblocks.com/c/brsketchart1 \n            You can find here: ☝️"
    
    elif "dice" in user_message:
        dados = list(range(1,7))
        # Embaralha a lista de números 
        random.shuffle(dados)
        return dados[1]
   

    return "Hello! This is a test for Mr. Sketchy Bot. I'm still learning. Thank you for your patience."
