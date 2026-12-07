# AiTrend Calculator

Calculadora desktop para simular a venda de iPhones com aparelho na troca e gerar a mensagem pronta para o WhatsApp.

## ⬇️ Download

### Windows

**[Baixar AiTrendCalculator.exe](https://github.com/eduardoanesio/aitrend-calculator/releases/latest/download/AiTrendCalculator.exe)** (Windows 10 e 11)

Depois de baixar, é só dar dois cliques. Não precisa instalar nada.

Na primeira vez, o Windows pode mostrar o aviso **"O Windows protegeu o computador"**. Ele aparece porque o programa é novo e ainda não tem assinatura digital. Para abrir mesmo assim, clique em **Mais informações** e depois em **Executar assim mesmo**.

### Mac

**[Baixar AiTrendCalculator-macOS.zip](https://github.com/eduardoanesio/aitrend-calculator/releases/latest/download/AiTrendCalculator-macOS.zip)** (Macs com chip Apple: M1 ou mais novo)

1. Abra o zip baixado e arraste **AiTrendCalculator** para a pasta **Aplicativos**.
2. Abra o app. Na primeira vez, o macOS vai bloquear, porque o app não é registrado na Apple. Clique em **OK** (ou **Concluído**).
3. Vá em **Ajustes do Sistema → Privacidade e Segurança**, role até o aviso sobre o AiTrendCalculator e clique em **Abrir Mesmo Assim**. Confirme com sua senha.

Isso só é preciso uma vez. Nas próximas, o app abre normalmente.

Versões anteriores e o código SHA256 de cada arquivo ficam na página de [Releases](https://github.com/eduardoanesio/aitrend-calculator/releases).

- Calcula o saldo PIX (preço menos o valor da troca), o débito e as parcelas de 1x a 18x, com multiplicadores configuráveis.
- Monta a mensagem a partir de um template editável, com emojis.
- Copia a mensagem ou abre o WhatsApp com o texto preenchido. Quem escolhe o contato e confirma o envio é você.
- Funciona offline. Configurações ficam em `%APPDATA%\AiTrendCalculator\settings.json` (Windows).

## Como rodar a partir do código

Para quem quer modificar o programa. Requer Python 3.13.

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

Teste automático (abre e fecha a interface sozinho):

```bash
.venv\Scripts\python app.py --self-test
```

Para não mexer nas suas configurações durante o teste, aponte `AITREND_CONFIG_DIR` para outra pasta.

Para gerar o `.exe` (sai em `dist\AiTrendCalculator.exe`):

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

## Estrutura

| Arquivo | Conteúdo |
|---|---|
| `app.py` | Interface (CustomTkinter) |
| `core.py` | Cálculos, mensagem e configurações |
| `catalog.py` | Modelos de iPhone e capacidades |
| `emoji_art.py` | Emojis do template |
| `windows_icon.py` | Ícone nativo do Windows conforme o DPI |

## Licença

Código sob a [licença MIT](LICENSE).

Os emojis em `assets/emoji` são do [Twemoji](https://github.com/twitter/twemoji), licenciados sob CC BY 4.0. Veja `assets/emoji/ATTRIBUTION.txt` e `assets/emoji/LICENSE-GRAPHICS.txt`.
