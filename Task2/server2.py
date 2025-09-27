from socket import *
import os
import re
import time
from urllib.parse import urlparse, parse_qs

serverPort = 9904

WEB_ROOT = os.path.abspath(os.path.dirname(__file__))  

def sanitize_path(path):
    path = re.sub(r'\.\.', '', path)  
    path = re.sub(r'\/\/', '/', path)  
    
    # Make sure path doesn't try to go outside the web root
    path = path.lstrip('/')  
    return path

def GetFilePath(MainPath):
    parsed_url = urlparse(MainPath)
    query_params = parse_qs(parsed_url.query)
    
    filename = query_params.get("filename", [None])[0]
    
    # Resolve the file path to serve:
    if filename:
        return sanitize_path(filename)
    elif parsed_url.path == "/":
        return "html/main_en.html"
    elif parsed_url.path == "/en":
        return "html/main_en.html"
    elif parsed_url.path == "/index.html":
        return "html/main_en.html"
    elif parsed_url.path == "/main_en.html":
        return "html/main_en.html"
    elif parsed_url.path == "/ar":
        return "html/main_ar.html"
    else:
        return sanitize_path(parsed_url.path[1:])  

def Convert_Path_To_Local(path):
    if path == "/" or path == "/en" or path == "main_en.html" or path == "index.html":
        File = "html/main_en.html"
    elif path == "/main_ar.html" or path == "main_ar.html":
        File = "html/main_ar.html"
    elif path.startswith("imgs/"):
        File = path  
    elif path.startswith("css/"):
        File = path 
    elif path.startswith("html/"):
        File = path  
    else:
        File = "html/" + path  
    
    return sanitize_path(File)
    
def Get_Cont_Kind(path):
    CONTENT_TYPES = {
        '.html': 'text/html',
        '.css': 'text/css',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.mp4': 'video/mp4'
    }
    
    ext = os.path.splitext(path)[1].lower()  # Convert to lowercase 
    type = CONTENT_TYPES.get(ext, 'application/octet-stream')
    return type

def Get_Response_Msg(File_path, TheCont):
    type = Get_Cont_Kind(File_path)
    response = ("HTTP/1.1 200 OK\r\n"
        f"Content-Type: {type}\r\n"
        f"Content-Length: {len(TheCont)}\r\n"
        "\r\n").encode() + TheCont
    return response

def Check_File(File_path):
    full_path = os.path.normpath(os.path.join(WEB_ROOT, File_path))
    
    if not full_path.startswith(WEB_ROOT):
        print(f"[SECURITY] Attempted access outside web root: {File_path}")
        return None
    
    if os.path.isfile(full_path):
        try:
            with open(full_path, 'rb') as file:
                TheCont = file.read()
                Response = Get_Response_Msg(File_path, TheCont)
                return Response
        except Exception as e:
            print(f"[ERROR] Failed to read file: {e}")
            return None
    else:
        return None

def Get_Google_value(extension):
    if extension.lower() in ['.jpg', '.jpeg', '.png', '.gif']:
        return 'isch'
    elif extension.lower() in ['.mp4', '.mov']:
        return 'vid'
    else:
        return None

def Get_307Redirect(path):
    extension = os.path.splitext(path)[1]
    FileName = os.path.basename(path)
    value = Get_Google_value(extension)
    if value is not None:
        URL = f"https://www.google.com/search?q={FileName}&tbm={value}"
        Response = ("HTTP/1.1 307 Temporary Redirect\r\n"
            f"Location: {URL}\r\n"
            "\r\n"
        ).encode()
        return Response
    else:
        return None

def Get_404Error(IP_Address, Port_Number):
    html_content = f"""<html>
    <head><title>404 Not Found</title></head>
    <body>
        <h1 style='color:red;'>File Not Found !</h1>
        <p>HTTP/1.1 404 Not Found, Client IP: {IP_Address}, Port number : {Port_Number}</p>
    </body>
    </html>
    """
    Error_Response = ("HTTP/1.1 404 Not Found\r\n"
        "Content-Type: text/html\r\n"
        f"Content-Length: {len(html_content.encode())}\r\n"
        "\r\n").encode() + html_content.encode()
    return Error_Response

def Send_Response(File_path, address, connectionSocket):
    File_path = sanitize_path(File_path)
    Response = Check_File(File_path)
    type = Get_Cont_Kind(File_path)
    if Response:
        print(f"[RESPONSE] 200 OK - File: {File_path}- Content-Type:{type} - Client: {address[0]}:{address[1]} - Server Port: {serverPort}")
        connectionSocket.sendall(Response)
        return
    
    # try to apply path conversion
    converted_path = Convert_Path_To_Local(File_path)
    Response = Check_File(converted_path)
    
    if Response:
        print(f"[RESPONSE] 200 OK - File: {converted_path} (converted from {File_path})- Content-Type:{type} - Client: {address[0]}:{address[1]} - Server Port: {serverPort}")
        connectionSocket.sendall(Response)
        return
        
    # If still not found, try redirect or error
    Redirect_Response = Get_307Redirect(File_path)
    if Redirect_Response:
        print(f"[RESPONSE] 307 Temporary Redirect - File: {File_path}- Content-Type:{type} - Client: {address[0]}:{address[1]} - Server Port: {serverPort}")
        connectionSocket.sendall(Redirect_Response)
    else:
        print(f"[RESPONSE] 404 Not Found - File: {File_path}- Content-Type:{type} - Client: {address[0]}:{address[1]} - Server Port: {serverPort}")
        Error404_Response = Get_404Error(address[0], address[1])
        connectionSocket.sendall(Error404_Response)

def main():
    serverSocket = socket(AF_INET, SOCK_STREAM)
    serverSocket.bind(('', serverPort))
    serverSocket.listen(1)
    print(f"[SERVER] Started on port {serverPort}")
    while True:
        connectionSocket, address = serverSocket.accept()
        try:
            data = connectionSocket.recv(1024).decode()
            if not data:
                connectionSocket.close()
                continue
                
            request_lines = data.splitlines()
            if not request_lines:
                connectionSocket.close()
                continue
                
            Line = request_lines[0]
            parts = Line.split()
            
            if len(parts) < 3:
                print(f"[ERROR] Invalid request format from {address[0]}:{address[1]}")
                connectionSocket.close()
                continue
                
            M, path, protocol = parts
            print(f"[REQUEST] {M} {path} {protocol} - Client: {address[0]}:{address[1]}")
            
            File_Path = GetFilePath(path)
            Send_Response(File_Path, address, connectionSocket)
            
        except Exception as e:
            print(f"[ERROR] Exception occurred with client {address[0]}:{address[1]}: {e}")
        finally:
            connectionSocket.close()

if __name__ == "__main__":
    main()