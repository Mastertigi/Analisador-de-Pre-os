# run.py
import sys
import asyncio
import uvicorn

# Configura o Windows para usar o Proactor (Obrigatório para Playwright)
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

if __name__ == "__main__":
    print("Iniciando servidor... (Reload desativado para compatibilidade com Playwright/Windows)")
    # reload=False é OBRIGATÓRIO aqui, senão o subprocesso perde a configuração do loop
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)