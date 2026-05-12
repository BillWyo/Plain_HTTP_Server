#!/usr/bin/env python3
"""launcher.pyw  —  Plain_HTTP_Server v1.0"""

import os
import sys
import socket
import threading
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import transfer

_PORT = 5000


def _get_ip():
    try:
        return socket.gethostbyname(socket.gethostname())
    except Exception:
        return '127.0.0.1'


# Cow butt — Holstein patch fans upward from anus (concave-up shape).
# Tail is slightly right of center; three frames swing it right / straight / left.
_BODY = """\
      _______________________
     /                       \\
    /  ▓▓              ▓▓▓▓   \\
   / ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓  \\
  /   ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓    \\
 |     ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓       |
 |       ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓          |
 |          ▓▓▓▓▓▓▓▓▓▓              |
 |            ▓▓▓▓▓▓▓               |
 |              ▓▓▓▓                |
 |               ▓▓                 |
 |                o                 |
 |___________________________________|
      |    |             |    |
     ( )   |             |   ( )
           |_____________|"""

_TAILS = [
    "                 |   \\",   # swinging right
    "                 |   |",   # straight down
    "                /|   |",   # swinging left
]


class _App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Plain HTTP Server")
        self.resizable(False, False)
        self.configure(bg='white')
        self.protocol('WM_DELETE_WINDOW', self._close)

        self._ip      = _get_ip()
        self._running = False
        self._fidx    = 0
        self._build()
        self._tick()

    def _build(self):
        pad  = 12
        mono = ('Courier New', 10)

        # Cow art
        self._art_var = tk.StringVar(value=_BODY + '\n' + _TAILS[0])
        tk.Label(self, textvariable=self._art_var,
                 font=mono, bg='white', fg='black',
                 justify='left').pack(padx=pad, pady=(pad, 4))

        tk.Frame(self, height=1, bg='#cccccc').pack(fill='x', padx=pad)

        # Info panel
        info = tk.Frame(self, bg='white')
        info.pack(padx=pad, pady=8, fill='x')

        tk.Label(info,
                 text='LAN text & file transfer — no install needed on other devices.',
                 font=('Arial', 9), bg='white', fg='#666666').pack(anchor='w')

        tk.Label(info, text=f'This machine:    {self._ip}',
                 font=('Arial', 10, 'bold'), bg='white').pack(
                 anchor='w', pady=(6, 0))

        tk.Label(info,
                 text=f'Open in browser:  http://{self._ip}:{_PORT}',
                 font=('Arial', 10), bg='white', fg='#0055cc').pack(anchor='w')

        # Status
        self._sv   = tk.StringVar(value='●  STOPPED')
        self._slbl = tk.Label(self, textvariable=self._sv,
                               font=('Arial', 11, 'bold'),
                               bg='white', fg='#bb1111')
        self._slbl.pack(pady=(6, 6))

        tk.Frame(self, height=1, bg='#cccccc').pack(fill='x', padx=pad)

        # Buttons
        row = tk.Frame(self, bg='white')
        row.pack(padx=pad, pady=pad, fill='x')

        self._btn = tk.Button(
            row, text='Start Server',
            font=('Arial', 10, 'bold'),
            bg='#222222', fg='white', activebackground='#444444',
            relief='flat', padx=14, pady=7,
            command=self._start)
        self._btn.pack(side='left', padx=(0, 8))

        tk.Button(row, text='Exit',
                  font=('Arial', 10),
                  bg='#777777', fg='white', activebackground='#999999',
                  relief='flat', padx=14, pady=7,
                  command=self._close).pack(side='left')

    def _start(self):
        if self._running:
            return
        self._running = True
        self._btn.configure(state='disabled', bg='#555555')
        self._sv.set('●  RUNNING')
        self._slbl.configure(fg='#1a8a1a')
        threading.Thread(target=transfer.start_server, daemon=True).start()

    def _tick(self):
        self._fidx = (self._fidx + 1) % len(_TAILS)
        self._art_var.set(_BODY + '\n' + _TAILS[self._fidx])
        self.after(400, self._tick)

    def _close(self):
        if self._running:
            transfer.stop_server()
        self.destroy()


if __name__ == '__main__':
    _App().mainloop()
