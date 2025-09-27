from socket import *
import threading
import time
import random


server_port = 6000
UDP_Port = 6001 
Min_Players_Num = 2  # Allow a single player to start the game
Max_Players_Num=4
Start_Game = False

TCP_S = socket(AF_INET,SOCK_STREAM)
TCP_S.bind(('',server_port))
TCP_S.listen(5)
udp_sock = socket(AF_INET, SOCK_DGRAM)
udp_sock.bind(('', UDP_Port))

players = {}
game_in_progress = False
disconnect_vote_in_progress = False
disconnect_handler_active = False  
game_over = threading.Event()



def Generate_Secret_number():
    secret_number = random.randint(1, 100)
    return secret_number
   
def Check_Unique_Name(name):
    if name in players:
        return False
    return True

def handle_disconnect(disconnected_player):
    """Handle a player disconnection by asking remaining players if they want to continue"""
    global disconnect_handler_active, game_in_progress
    
    # Set flag to prevent multiple handlers running simultaneously
    if disconnect_handler_active:
        return
    
    disconnect_handler_active = True
    
    print(f"[SERVER] Player {disconnected_player} disconnected.")
    
    # Remove the disconnected player
    remove_player(disconnected_player)
    
    if not players:  # If no players left
        handle_no_players_remaining()
        return
    
    # Ask each remaining player if they want to continue
    ask_players_to_continue(disconnected_player)
    
    disconnect_handler_active = False

def remove_player(player_name):
    if player_name in players:
        del players[player_name]

def handle_no_players_remaining():
    global game_in_progress, disconnect_handler_active
    
    print("[SERVER] No players remaining. Game ended.")
    game_in_progress = False
    disconnect_handler_active = False

def ask_players_to_continue(disconnected_player):
    """Ask each remaining player if they want to continue"""
    global game_in_progress
    
    staying_players = []
    leaving_players = []
    
    # Ask each player individually if they want to continue
    for player_name in list(players.keys()):
        try:
            player_conn = players[player_name]['conn']
            players[player_name]['awaiting_continue'] = True
            
            player_conn.send(f"[CONTINUE_PROMPT] Player {disconnected_player} disconnected.".encode())
            
            response = get_player_response(player_conn, 20)  # 20 seconds to respond
            
            players[player_name]['awaiting_continue'] = False
            
            if response.lower().startswith('y'):
                print(f"[RESPONSE] Player {player_name} chose to continue.")
                staying_players.append(player_name)
            else:
                print(f"[RESPONSE] Player {player_name} chose to leave.")
                leaving_players.append(player_name)
                
        except Exception as e:
            print(f"[ERROR] Player {player_name}: {e}")
            # This player has also disconnected
            leaving_players.append(player_name)
    
    for player_name in leaving_players:
        remove_player(player_name)
    
    if not players:
        handle_no_players_remaining()
        return
    
    # If we still have players, continue the game
    print(f"[SERVER] Game continues with {len(players)} player(s).")
    
    # Inform staying players that the game continues
    for player_name in staying_players:
        try:
            players[player_name]['conn'].send("[SERVER] Game continues with remaining players.\n".encode())
            # Send a new game prompt to get back to gameplay
            players[player_name]['conn'].send("Your guess: ".encode())
        except Exception as e:
            print(f"[ERROR] Failed to send continue message to {player_name}: {e}")

def get_player_response(player_conn, timeout_seconds):
    player_conn.settimeout(timeout_seconds)
    try:
        response = player_conn.recv(1024).decode().strip().lower()
        player_conn.settimeout(None)  # Reset timeout
        return response
    except Exception as e:
        print(f"[ERROR] Timeout or error getting player response: {e}")
        player_conn.settimeout(None)  
        return "no"  # Default to "no" if there's an error

def send_message_to_all_players(message):
    """Send a message to all players"""
    for player_name in list(players.keys()):
        try:
            players[player_name]['conn'].send(message.encode())
        except:
            pass  # Silently ignore errors when sending messages

def monitor_player_connection(player_name):
    while player_name in players and game_in_progress:
        try:
            # Send a small heartbeat message
            players[player_name]['conn'].send("".encode())
            time.sleep(5)  # Check every 5 seconds
        except:
            print(f"[DISCONNECT] Lost connection to player {player_name}")
            try:
                handle_disconnect(player_name)
            except Exception as e:
                print(f"[ERROR] Error handling disconnect for {player_name}: {e}")
            break

def Start_The_Game():
    global game_in_progress

    while True:
        game_in_progress = True
        secret_number = Generate_Secret_number()
        print(f"[GAME] New secret number generated: {secret_number}")
        game_over = False

        for player_name in list(players.keys()):
            threading.Thread(target=monitor_player_connection, args=(player_name,), daemon=True).start()
        start_time = time.time()
        while not game_over and game_in_progress:
            if time.time() - start_time >= 60:  # 60-second timeout
                print("[GAME] Time is up! No winner this round.")
                send_message_to_all_players("====\GAME RESULTS====\n No one guessed the number in 60 seconds. Round failed.\n")

                # Start new round or end game depending on players
                if len(players) < 1:
                    print("[GAME] Not enough players to continue")
                    game_in_progress = False
                    break

                send_message_to_all_players("New round starting... Guess a number between 1 and 100\n")
                break
                
            try:
                data, client_addr = udp_sock.recvfrom(1024)
                msg = data.decode().strip()

                if msg.startswith("GUESS"):
                    try:
                        parts = msg.split()
                        player_name = parts[1]
                        guess = int(parts[2])
                        print(f"[UDP] Received guess {guess} from {player_name} ({client_addr})")

                        if player_name in players:
                            if players[player_name]['udp'] is None:
                                players[player_name]['udp'] = client_addr
                                print(f"[UDP] Registered {player_name} with address {client_addr}")

                            if guess < 1 or guess > 100:
                                udp_sock.sendto("WARNING: Guess must be 1–100".encode(), client_addr)
                                continue

                            if guess < secret_number:
                                udp_sock.sendto("HIGHER".encode(), client_addr)
                            elif guess > secret_number:
                                udp_sock.sendto("LOWER".encode(), client_addr)
                            else:
                                udp_sock.sendto("CORRECT".encode(), client_addr)
                                print(f"[GAME] Winner: {player_name} ({client_addr})")

                                # Notify all players via TCP
                                for name, info in list(players.items()):
                                    try:
                                        info['conn'].send(
                                            f"====\GAME RESULTS====\n Target Number Was : {secret_number}\n Winner : {player_name} \n".encode()
                                        )
                                    except Exception as e:
                                        print(f"[Error notifying {name}]: {e}")
                                        try:
                                            handle_disconnect(name)
                                        except Exception as e2:
                                            print(f"[ERROR] Error handling disconnect: {e2}")

                                game_over = True

                                time.sleep(3)
                                
                                if len(players) < 1:
                                    print("[GAME] Not enough players to continue")
                                    game_in_progress = False
                                    break
                                
                                for name, info in list(players.items()):
                                    try:
                                        info['conn'].send(
                                            "New round starting... Guess a number between 1 and 100\n".encode()
                                        )
                                    except Exception as e:
                                        print(f"[Error sending new round to {name}]: {e}")
                                        try:
                                            handle_disconnect(name)
                                        except Exception as e2:
                                            print(f"[ERROR] Error handling disconnect: {e2}")

                    except ValueError:
                        udp_sock.sendto("Invalid guess.".encode(), client_addr)
                    except IndexError:
                        udp_sock.sendto("Invalid format. Use: GUESS [name] [number]".encode(), client_addr)
            except Exception as e:
                print(f"[UDP ERROR]: {e}")
                time.sleep(0.1)  
        
        if not game_in_progress:
            print("[GAME] Game ended due to disconnections or vote")
            break
        
        time.sleep(1)

def Waiting_To_Start_The_Game(connectionSocket):
    global Start_Game 
    time.sleep(10)
    if len(players) >= Min_Players_Num and not Start_Game:
        Start_Game = True
        print("Starting game with", len(players), "players")
        threading.Thread(target=Start_The_Game, daemon=True).start()
        for player_name, player_info in list(players.items()):
            try:
                player_info['conn'].send("Game started! Guess a number between 1 and 100.".encode())
            except Exception as e:
                print(f"[Send error to {player_name}]:", e)
                try:
                    handle_disconnect(player_name)
                except Exception as e2:
                    print(f"[ERROR] Error handling disconnect: {e2}")
        
def Handle_Client_Communication(player_name, connectionSocket):
    while player_name in players and game_in_progress:
        try:
            msg = connectionSocket.recv(1024).decode().strip()
            if not msg:  # Empty message indicates disconnection
                print(f"[CONNECTION] Player {player_name} disconnected")
                try:
                    handle_disconnect(player_name)
                except Exception as e:
                    print(f"[ERROR] Error handling disconnect: {e}")
                break
        except Exception as e:
            print(f"[CONNECTION ERROR] Player {player_name}: {e}")
            try:
                handle_disconnect(player_name)
            except Exception as e2:
                print(f"[ERROR] Error handling disconnect: {e2}")
            break

def send_message_to_all_players(message):
    def send_to_player(player_name, message):
        try:
            players[player_name]['conn'].send(message.encode())
        except Exception as e:
            print(f"[ERROR] Could not send to {player_name}: {e}")
            # Handle disconnected player
            try:
                handle_disconnect(player_name)
            except Exception as e2:
                print(f"[ERROR] Error handling disconnect: {e2}")

    threads = []
    for player_name in list(players.keys()):
        # Create a new thread for each player to send the message concurrently
        thread = threading.Thread(target=send_to_player, args=(player_name, message))
        threads.append(thread)
        thread.start()

    # Optionally, wait for all threads to finish if you need to block until done
    for thread in threads:
        thread.join()

def Accept_Clients(connectionSocket, addr):
    global Start_Game, players
    
    try:
        msg = connectionSocket.recv(1024).decode()
        if not msg.startswith("JOIN "):
            connectionSocket.send("Invalid join command. Please use 'JOIN [name]'".encode())
            connectionSocket.close()
            return
            
        name = msg.split()[1]
        if Check_Unique_Name(name):
            players[name] = {'conn': connectionSocket, 'udp': None}
            print(f"New connection from {addr} as {name}")
            
            for player_name in list(players.keys()):
                if player_name != name:  
                    try:
                        players[player_name]['conn'].send(f"New player joined: {name}\n".encode())
                    except Exception as e:
                        print(f"[ERROR] Could not notify {player_name} about new player: {e}")
            
            # Send the current player list to the new player
            other_players = [p for p in players.keys() if p != name]
            player_list = ", ".join(other_players)
            
            # Only send other players list if there are any
            if player_list:
                connectionSocket.send(f"Current players: {player_list}\n".encode())
            
            connectionSocket.send(f"Waiting for game to start. Need {Min_Players_Num} players...\n".encode())

            # Start a thread to handle communication with this client
            threading.Thread(target=Handle_Client_Communication, args=(name, connectionSocket), daemon=True).start()
            
            Waiting_To_Start_The_Game(connectionSocket)
        else:
            connectionSocket.send("The name is already used! Please choose another one..".encode())
            connectionSocket.close()

    except Exception as E:
        print("[Error in Accept_Clients]:", E)
        try:
            connectionSocket.close()
        except:
            pass
    
def Accept_Incoming_Clients():
    while True:
        try:
            connectionSocket, addr = TCP_S.accept()
            threading.Thread(target=Accept_Clients, args=(connectionSocket, addr)).start()
        except Exception as e:
            print(f"[Error accepting connection]: {e}")
            time.sleep(1)  

def main():
    print(f"Server Started on <Server host> : TCP {server_port}, UDP {UDP_Port}\n")
    Accept_Incoming_Clients()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down.")
    finally:
        TCP_S.close()

if __name__ == "__main__":
    main()