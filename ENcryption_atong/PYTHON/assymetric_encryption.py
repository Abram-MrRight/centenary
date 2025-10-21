import base64
import os
from pathlib import Path
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_OAEP

BASE_DIR = Path(__file__).resolve().parent.parent
# CERTS_DIR = os.path.join(BASE_DIR, '/certs')
CERTS_DIR = os.path.join(BASE_DIR, 'certs')
print(BASE_DIR,CERTS_DIR,".................>####")

########## READ THE PUBLIC KEY AND PRIVATE KEYS FROM A DIRECTORY ##########
def encrypt_message(a_message):
    a_message = a_message.encode('utf-8')
    # publickey = RSA.import_key(open(str(BASE_DIR)+str(CERTS_DIR) + '/cente_bank.crt', 'r').read())
    publickey_path = os.path.join(CERTS_DIR, 'cente_bank.crt')
    publickey = RSA.import_key(open(publickey_path, 'r').read())

    print (publickey, "...........the full directory")
    encryptor = PKCS1_OAEP.new(publickey)
    encrypted_msg = encryptor.encrypt(a_message)
    encoded_encrypted_msg = base64.b64encode(encrypted_msg)
    return encoded_encrypted_msg.decode('utf-8')  # decode to remove b'text...'

# Prompt the user to enter text
if __name__ == "__main__":
    user_input = input("Please enter the text to encrypt: ")

    # Encrypt the user input
    encrypted_output = encrypt_message(user_input)

    # Print the encrypted message
    print(f"\nEncrypted message:\n{encrypted_output}")

