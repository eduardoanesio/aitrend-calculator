# AiTrend Calculator

Calculadora desktop para simular a venda de iPhones com aparelho na troca e gerar a mensagem pronta para o WhatsApp.

- Calcula o saldo PIX (preço menos o valor da troca), o débito e as parcelas de 1x a 18x, com multiplicadores configuráveis.
- Monta a mensagem a partir de um template editável, com emojis.
- Copia a mensagem ou abre o WhatsApp com o texto preenchido. Quem escolhe o contato e confirma o envio é você.
- Funciona offline. Configurações ficam em `%APPDATA%\AiTrendCalculator\settings.json` (Windows).

## Como rodar

Requer Python 3.13.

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
