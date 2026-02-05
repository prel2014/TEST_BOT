import tkinter as tk
from tkinter import messagebox
def calcular():
    try:
        resultado.set(eval(entry.get()))
    except Exception as e:
        messagebox.showerror('Error', str(e))
root = tk.Tk()
tk.Label(root, text='Calculadora Científica').pack()
entry = tk.Entry(root)
entry.pack()
tk.Button(root, text='=', command=calcular).pack()
resultado = tk.StringVar()
tk.Entry(root, textvariable=resultado).pack()
root.mainloop()