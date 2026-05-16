import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import subprocess
import os
import sys
from datetime import datetime
from threading import Thread
from ports.config_loader import ApplicationConfigurationService
from adapters.grok_ai_adapter import XAiGrokAdapter

class TkinterTerminalChatbotUI:
    def __init__(self, grok_adapter: XAiGrokAdapter):
        self.grok = grok_adapter
        self.repo_path = ApplicationConfigurationService.get_string("GIT_TARGET_REPOSITORY_PATH", ".")
        self.tests_passed = False
        self.root = tk.Tk()
        self.root.title("Hexagonal Operations Control Hub")
        self.root.geometry("900x600")
        self._build_ui()

    def _build_ui(self):
        ttk.Label(self.root, text="Integrated Enterprise Developer Control Hub", font=("Helvetica", 12, "bold"), padding=10).pack(fill="x")
        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=10, pady=5)
        
        t1 = ttk.Frame(nb); nb.add(t1, text="💻 Git & Code Operations")
        t2 = ttk.Frame(nb); nb.add(t2, text="🐳 Docker Infrastructure")
        
        # Build Tab 1 Layout
        mp = ttk.PanedWindow(t1, orient="horizontal"); mp.pack(fill="both", expand=True, padx=5, pady=5)
        cf = ttk.LabelFrame(mp, text=" Grok Chatbot "); mp.add(cf, weight=3)
        self.ch = scrolledtext.ScrolledText(cf, state="disabled", height=15); self.ch.pack(fill="both", expand=True, pady=5)
        inf = ttk
