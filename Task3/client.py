from socket import *
import sys
import time
import threading
import os

server_IP = 'localhost'
server_port = 6000
UDP_Port = 6001
game_over_event = threading.Event()
new_round_event = threading.Event()  


player_name = None


def clear_console():
    os.system('cls' if os.name == 'nt' else 'clear')

def Open_TCP_Connection():
    TCP_C = socket(AF_INET, SOCK_STREAM)
    try:
        TCP_C.connect((server_IP, server_port))
        return TCP_C
    except error as e:
        print(f"Failed to connect: {e}")
        sys.exit(1)

def Send_Join_MSG(TCP_C, Player_Name):
    join_meg = f"JOIN {Player_Name}"
    TCP_C.send(join_meg.encode())

def Get_Server_msg(TCP_C):
    msg = TCP_C.recv(1024).decode()
    return msg

def udp_guessing_phase():
    udp_sock = socket(AF_INET, SOCK_DGRAM)
    udp_sock.settimeout(10)
    clear_console()
    print("\n=== GUESSING GAME STARTED ===")
    print("Enter a number between 1 and 100")

    user_input = [None]
    input_ready = threading.Event()
    input_ready.set()  

    def get_input():
        while not game_over_event.is_set():
            input_ready.wait()
            
            # Get input
            guess = input("\nYour guess: ")
            
            # Process input if game is still active
            if not game_over_event.is_set():
                user_input[0] = guess
                input_ready.clear()

    input_thread = threading.Thread(target=get_input)
    input_thread.daemon = True
    input_thread.start()

    while not game_over_event.is_set() and not new_round_event.is_set():  
        if user_input[0] is not None:
            guess = user_input[0].strip()
            user_input[0] = None  # reset for next input

            if not guess:
                input_ready.set()  # Re-enable input if empty
                continue

            udp_sock.sendto(f"GUESS {player_name} {guess}".encode(), (server_IP, UDP_Port))

            try:
                data, addr = udp_sock.recvfrom(1024)
                response = data.decode()

                if response == "CORRECT":
                    print("🎉 CORRECT! You've won the game!")
                    time.sleep(3)
                    break
                elif response == "HIGHER":
                    print("Try HIGHER!")
                    input_ready.set()
                elif response == "LOWER":
                    print("Try LOWER!")
                    # Re-enable input immediately
                    input_ready.set()
                else:
                    print(f"Server says: {response}")
                    input_ready.set()

            except timeout:
                print("No response from server (timeout). Retrying...")
            except error as e:
                print(f"UDP Error: {e}")
        else:
            time.sleep(0.1)  

    if game_over_event.is_set():
        print("Game over!")
    udp_sock.close()
    print("\n=== GAME ENDED ===")

def Get_Users_Name(TCP_C):
    global player_name
    while True:
        Player_Name = input("\nPlease enter your name: ")
        
        Send_Join_MSG(TCP_C, Player_Name)
        msg = Get_Server_msg(TCP_C)
        
        if "already used" in msg.lower():
            print("This name is already taken. Please choose another name.")
            continue
        else:
            player_name = Player_Name
            return msg, Player_Name 

def listen_tcp_messages(tcp_sock):
    while True:
        try:
            msg = tcp_sock.recv(1024).decode()
            if not msg:  
                print("\nLost connection to server.")
                print("Exiting game...")
                os._exit(0)  # Force exit the program

            print(f"\n {msg}")


            # Handle game status updates
            if "won the game" in msg.lower():
                game_over_event.set()
                
            if "new round starting" in msg.lower():
                new_round_event.set()
                game_over_event.set()  # Also set game_over_event to exit current guessing phase
            
            
            if "disconnected" in msg.lower() or "continue" in msg.lower() and "?" in msg:
                response = input("\nServer is asking if you want to continue the game (yes/no): ").strip().lower()
                tcp_sock.send(response.encode())
                
                
                if not response.startswith('y'):
                    print("You voted to end the game. Waiting for server confirmation...")
                
        except Exception as e:
            print("\n[CONNECTION ERROR] Lost connection to server.")
            print("Exiting game...")
            os._exit(0)  

def main():
    print("=== NUMBER GUESSING GAME CLIENT ===")
    
    TCP_C = Open_TCP_Connection()
    
    initial_msg, player_name = Get_Users_Name(TCP_C)
    print("UDP connection established!\n\n")
    

    threading.Thread(target=listen_tcp_messages, args=(TCP_C,), daemon=True).start()

    # Wait for the game to start if needed
    if "game started" in initial_msg.lower():
        print(f"{initial_msg}")
    else:
        print(f"{initial_msg}")
        waiting_for_start = True
        while waiting_for_start:
            try:
                msg = Get_Server_msg(TCP_C)
                if "game started" in msg.lower():
                    print(f"{msg}")
                    waiting_for_start = False
                elif "new round starting" in msg.lower():
                    new_round_event.set()
                else:
                    print(f"{msg}")
            except Exception as e:
                sys.exit(1)
    

    # Main game loop
    while True:
        game_over_event.clear()
        new_round_event.clear()
        
        # Play the current round
        udp_guessing_phase()
        
        if not new_round_event.is_set():
            break
            
        time.sleep(1)  
        clear_console()
        print("\n=== NEW ROUND STARTED ===")
        print("Enter a number between 1 and 100")


if __name__ == "__main__":
    main()