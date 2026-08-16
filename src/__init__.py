"""
Biblioteca de suporte da aplicação RSAC (config_app/main.py).

Não é um pacote de aplicação independente: reúne apenas os módulos que o
Tkinter GUI monolítico (config_app/main.py) importa diretamente —
tema visual e tipografia (src.presentation), parser de respostas JSON de IA,
gerenciador de servidores locais de IA e cache LRU (src.infrastructure).
"""

__version__ = "1.1.0"
