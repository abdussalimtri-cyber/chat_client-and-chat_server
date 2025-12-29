import socket
import threading
from datetime import datetime
import tkinter as tk
from tkinter import scrolledtext, ttk

class ChatClientGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Chat Client - Chatroom")
        self.root.geometry("800x600")

        # Tabbed interface for chats
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=10)

        # Fixed "All" tab for broadcasts
        self.all_tab = tk.Frame(self.notebook)
        self.notebook.add(self.all_tab, text="All")
        self.text_areas = {"All": scrolledtext.ScrolledText(self.all_tab, height=15, width=80)}
        self.text_areas["All"].pack(padx=10, pady=10)

        # Entry for Client ID
        tk.Label(root, text="Client ID:").pack()
        self.id_entry = tk.Entry(root, width=30)
        self.id_entry.pack(pady=2)

        # Entry for Server IP
        tk.Label(root, text="Server IP:").pack()
        self.ip_entry = tk.Entry(root, width=30)
        self.ip_entry.pack(pady=2)

        # Connect and Get Clients buttons
        button_frame = tk.Frame(root)
        button_frame.pack(pady=5)
        self.connect_button = tk.Button(button_frame, text="Connect to Server", command=self.connect_to_server)
        self.connect_button.pack(side=tk.LEFT, padx=5)
        self.get_clients_button = tk.Button(button_frame, text="Get Clients", command=self.get_clients)
        self.get_clients_button.pack(side=tk.LEFT, padx=5)

        # Entry field for messages
        tk.Label(root, text="Message:").pack()
        self.entry = tk.Entry(root, width=60)
        self.entry.pack(pady=5)

        # Client variables
        self.client_id = None
        self.host = None
        self.port = 12346
        self.socket = None

    def log_message(self, message, tab="All"):
        """Log message to the specified tab's display."""
        if tab not in self.text_areas:
            # Create new tab for private chat
            frame = tk.Frame(self.notebook)
            self.notebook.add(frame, text=tab)
            self.text_areas[tab] = scrolledtext.ScrolledText(frame, height=15, width=80)
            self.text_areas[tab].pack(padx=10, pady=10)
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.text_areas[tab].insert(tk.END, f"[{timestamp}] {message}\n")
        self.text_areas[tab].see(tk.END)

    def connect_to_server(self):
        """Connect to the server using entered values."""
        self.client_id = self.id_entry.get()
        self.host = self.ip_entry.get()
        if not self.client_id or not self.host:
            self.log_message("Error: Enter Client ID and Server IP", "All")
            return

        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.socket.send(self.client_id.encode())
            self.log_message(f"Connected to server as {self.client_id}", "All")
            self.connect_button.config(state='disabled')
            self.entry.bind("<Return>", self.send_message)
            threading.Thread(target=self.receive_messages, daemon=True).start()
        except Exception as e:
            self.log_message(f"Connection error: {e}", "All")

    def get_clients(self):
        """Request list of connected clients from server."""
        if self.socket:
            try:
                self.socket.send("LIST".encode())
            except Exception as e:
                self.log_message(f"Error requesting clients: {e}", "All")

    def send_message(self, event=None):
        """Send message to server based on active tab."""
        message = self.entry.get()
        if not message or not self.socket:
            return

        current_tab = self.notebook.tab(self.notebook.select(), "text")
        if current_tab == "All":
            formatted = "ALL:" + message
        else:
            formatted = f"TO:{current_tab}:{message}"

        try:
            self.socket.send(formatted.encode())
            self.log_message(f"You: {message}", current_tab)
            if message.lower() == "exit":
                self.socket.close()
                self.log_message("Disconnected", "All")
                self.socket = None
            self.entry.delete(0, tk.END)
        except Exception as e:
            self.log_message(f"Send error: {e}", "All")

    def receive_messages(self):
        """Receive messages from server and route to appropriate tab."""
        while True:
            try:
                data = self.socket.recv(1024).decode()
                if not data:
                    break
                if data.startswith("CLIENTS:"):
                    # Handle client list response
                    clients = data[8:].split(",")
                    self.log_message(f"Connected clients: {', '.join(clients)}", "All")
                elif "(ALL)" in data:
                    # Broadcast message
                    self.log_message(data, "All")
                else:
                    # Private message: parse sender and log to their tab
                    parts = data.split(" ", 2)
                    if len(parts) >= 3 and ":" in parts[1]:
                        sender = parts[1].split(":")[0]
                        self.log_message(data, sender)
                    else:
                        self.log_message(data, "All")  # Fallback
            except:
                self.log_message("Connection lost", "All")
                break


if __name__ == "__main__":
    root = tk.Tk()
    app = ChatClientGUI(root)
    root.mainloop()