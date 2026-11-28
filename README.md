# media//play

Aplicação local para transformar cursos e vídeos em outro idioma em uma experiência em português: transcrição automática, tradução de legendas, dublagem com voz sintética e player com áudio traduzido sincronizado.

## Nome do repositório

Sugestão principal: **`media-play`**. É curto, fácil de localizar e continua fazendo sentido mesmo se o projeto ganhar novos idiomas ou recursos.

Outras opções:

- `media-dub`
- `lingua-play`
- `dublab`
- `tradplay`

## Como funciona

1. Você importa uma pasta ou um vídeo pela página inicial.
2. O Whisper transcreve o áudio original.
3. O Ollama traduz cada trecho para português brasileiro.
4. O Piper gera a voz traduzida e cria uma faixa de áudio alinhada ao tempo do vídeo.
5. O player reproduz o vídeo original com a dublagem sincronizada, ou permite voltar ao áudio original.

O vídeo original não é alterado. Os dados de transcrição ficam no SQLite e os áudios gerados ficam em `data/dubs`.

## Instalação rápida (sem precisar ser dev)

1. **Baixe o projeto:** no GitHub, clique no botão verde **Code → Download ZIP** e extraia a pasta onde quiser (ex.: `Documentos\media-play`).
2. **Instale:** abra a pasta e dê dois cliques em **`instalar.cmd`**.
   - Ele instala sozinho o que faltar: Python 3.11, Ollama, as bibliotecas e o modelo de tradução.
   - Ele detecta se você tem placa NVIDIA (mais rápido) ou não (usa o processador).
   - Na primeira vez demora de 10 a 30 minutos, porque baixa alguns GB. Se a internet cair, é só rodar de novo: ele continua de onde parou.
   - Se o Windows mostrar "O Windows protegeu o computador", clique em **Mais informações → Executar assim mesmo**.
3. **Use:** dê dois cliques no atalho **media play** que apareceu na Área de Trabalho. O navegador abre sozinho.

Para fechar o servidor, dê dois cliques em `stop.cmd`.

### Assistir pelo celular

O PC faz a transcrição e a dublagem; o celular (ou tablet, ou outro PC) pode só assistir, desde que esteja **no mesmo Wi-Fi**.

1. Abra o media//play no PC. A janela do `start.cmd` mostra o link (ex.: `http://192.168.0.10:8000`), e a página inicial mostra um **QR code** no painel **Ver no celular**.
2. No celular, leia o QR code com a câmera ou digite o link no navegador.

Se o celular não abrir a página:

- O `instalar.cmd` pede permissão de administrador para liberar o firewall do Windows. Se você clicou em "Não", rode o instalador de novo e clique em **Sim**.
- A rede precisa estar como **Privada** no Windows: *Configurações → Rede e Internet → Wi-Fi (ou Ethernet) → sua rede → Perfil de rede: Privada*. Em redes públicas (café, faculdade) o acesso fica bloqueado de propósito.

Pelo celular dá para assistir, gerar dublagem e salvar o progresso. Importar e remover cursos só funciona no PC, para que ninguém na rede consiga mexer nas pastas do seu computador. Para desativar o acesso pela rede, troque `MEDIA_PLAY_HOST=0.0.0.0` por `MEDIA_PLAY_HOST=127.0.0.1` no `config.env`.

Vídeos `.mkv` e `.avi` podem não tocar no navegador do celular; `.mp4` e `.webm` funcionam na maioria dos aparelhos.

Na página inicial, o painel **Status da instalação** mostra se está tudo pronto (modo GPU/CPU, Ollama e modelo). Se algo aparecer com `!!`, rode o `instalar.cmd` de novo.

<details>
<summary>Opções do instalador</summary>

Para forçar um modo específico, abra o PowerShell na pasta e rode:

```powershell
.\instalar.cmd -Modo cpu      # força o processador (ex.: se a NVIDIA der erro)
.\instalar.cmd -Modo nvidia   # força a GPU NVIDIA
.\instalar.cmd -SemAtalho     # não cria atalho na Área de Trabalho
```

A escolha fica salva em `config.env`, lido automaticamente pelo `start.cmd`.

</details>

## Instalação manual (para desenvolvedores)

O `instalar.cmd` faz exatamente os passos abaixo. Use esta seção se preferir controlar cada etapa.

### Requisitos

- Windows 10/11 64-bit.
- Python 3.11 64-bit. Python 3.12 ou mais novo pode exigir ajustes nas dependências de IA.
- Ollama instalado e com o modelo `qwen3.5:latest` baixado.
- Internet na primeira instalação e no primeiro uso do Whisper, para baixar o modelo `small`.
- Para NVIDIA: driver NVIDIA atualizado e uma GPU com memória suficiente para o modelo escolhido.
- Para AMD ou computadores sem NVIDIA: o modo CPU funciona, mas a transcrição é mais lenta.

O projeto aceita vídeos `.mp4`, `.mkv`, `.avi`, `.mov`, `.webm` e `.m4v`. Não é necessário instalar o FFmpeg separadamente para o fluxo padrão do `faster-whisper`.

### 1. Instalar o Python

1. Baixe o Python 3.11 para Windows em [python.org](https://www.python.org/downloads/windows/).
2. No instalador, marque **Add python.exe to PATH**.
3. Feche e abra um novo PowerShell.
4. Confirme a instalação:

```powershell
py -3.11 --version
```

O resultado deve começar com `Python 3.11`.

### 2. Instalar o Ollama

Baixe e instale o Ollama para Windows em [ollama.com](https://ollama.com/download/windows). Depois, abra um PowerShell e baixe o modelo usado pelo projeto:

```powershell
ollama pull qwen3.5:latest
ollama list
```

Se o Ollama não estiver rodando como serviço, inicie-o em outra janela:

```powershell
ollama serve
```

O `media//play` acessa o Ollama localmente em `http://127.0.0.1:11434`. O próprio Ollama decide se usa GPU ou CPU para gerar a tradução; isso é separado da configuração do Whisper descrita abaixo.

### 3. Baixar o projeto e criar o ambiente virtual

```powershell
git clone <URL_DO_REPOSITORIO> media-play
cd media-play
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

#### NVIDIA / CUDA

Use o arquivo principal, que inclui as bibliotecas CUDA/cuDNN usadas pelo Whisper:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Antes de iniciar o projeto, configure o Whisper para CUDA:

```powershell
$env:MEDIA_PLAY_WHISPER_DEVICE="cuda"
$env:MEDIA_PLAY_WHISPER_COMPUTE_TYPE="float16"
.\start.cmd
```

Para confirmar que o driver NVIDIA está acessível:

```powershell
nvidia-smi
```

#### AMD ou CPU

AMD não usa o caminho CUDA deste projeto. Use o backend CPU do Whisper:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-cpu.txt
$env:MEDIA_PLAY_WHISPER_DEVICE="cpu"
$env:MEDIA_PLAY_WHISPER_COMPUTE_TYPE="int8"
.\start.cmd
```

O modo CPU é compatível com processadores AMD e Intel. Ele pode levar mais tempo para transcrever vídeos longos, mas não precisa de placa NVIDIA.

As variáveis de ambiente valem apenas para a janela atual do PowerShell. Para não precisar configurá-las sempre, salve-as em um arquivo `config.env` na raiz (veja a seção de configurações); o `start.cmd` lê esse arquivo automaticamente.

### 4. Iniciar e parar

Com o Ollama funcionando e o modo de processamento configurado:

```powershell
.\start.cmd
```

Abra [http://127.0.0.1:8000](http://127.0.0.1:8000) no navegador.

Para parar apenas o servidor do projeto:

```powershell
.\stop.cmd
```

O comando de parada não encerra o Ollama, pois ele pode estar sendo usado por outros projetos.

## Usar a aplicação

1. Na home, confira o painel **Status da instalação** (modo NVIDIA ou CPU, Ollama e modelo).
2. Cole o caminho de uma pasta com vídeos ou de um vídeo único.
   - Se a pasta tiver subpastas, cada subpasta vira um **módulo** do curso. Exemplo:

     ```text
     D:\Estudos\React\             -> curso "React"
       00-boas-vindas.mp4          -> aula avulsa (aparece primeiro)
       01-Introducao\aula 1.mp4    -> módulo "01 Introducao"
       02-Hooks\useState.mp4       -> módulo "02 Hooks"
       02-Hooks\Extras\bonus.mp4   -> módulo "02 Hooks / Extras"
     ```

   - A ordem segue os números dos nomes (`aula 2` vem antes de `aula 10`). Pastas ocultas, como `.git`, são ignoradas.
3. Clique em **Adicionar**.
4. Aguarde as aulas saírem de `processando` para `pronto`.
5. Abra uma aula pronta.
6. No player, clique em **Gerar dublagem** se ainda não houver áudio traduzido.
7. Quando terminar, clique em **Ativar dublagem**.

No player, a faixa de áudio em português acompanha o relógio do vídeo durante reprodução, pausa, seek e mudança de velocidade. A transcrição também pode ser usada para pular diretamente para um trecho.

## Configurações do Whisper

O padrão é o modo NVIDIA:

```text
MEDIA_PLAY_WHISPER_DEVICE=cuda
MEDIA_PLAY_WHISPER_COMPUTE_TYPE=float16
MEDIA_PLAY_WHISPER_MODEL=small
```

Para CPU:

```text
MEDIA_PLAY_WHISPER_DEVICE=cpu
MEDIA_PLAY_WHISPER_COMPUTE_TYPE=int8
MEDIA_PLAY_WHISPER_MODEL=small
```

Essas variáveis podem ficar no arquivo `config.env` (uma por linha, `NOME=valor`). Variáveis definidas na janela do PowerShell têm prioridade sobre o arquivo.

Modelos maiores podem melhorar a transcrição, mas exigem mais memória e tempo:

```powershell
$env:MEDIA_PLAY_WHISPER_MODEL="medium"
```

O modelo é carregado apenas quando o primeiro vídeo começa a ser processado. Por isso, erros de GPU ou configuração podem aparecer somente nesse momento.

## Pastas e arquivos importantes

```text
backend/app/       API FastAPI, pipeline, Whisper, tradução e dublagem
frontend/          interface da biblioteca, curso e player
data/media_play.db banco SQLite local
data/dubs/         faixas WAV geradas pela dublagem
cursos/            vídeos locais de exemplo ou importados manualmente
.run/              PID e logs do servidor
config.env         modo GPU/CPU salvo pelo instalador
```

Os arquivos de vídeo importados continuam no local original. Remover um curso ou uma aula do aplicativo não remove o arquivo de vídeo do disco.

## Solução de problemas

### “Ollama não respondeu”

Verifique se o aplicativo está aberto ou execute:

```powershell
ollama serve
ollama list
```

Confirme que `qwen3.5:latest` aparece na lista.

### Erro CUDA, `cublas` ou `cudnn`

Isso normalmente indica driver NVIDIA ausente, desatualizado ou modo CUDA selecionado em um computador sem NVIDIA. Para usar CPU, rode `.\instalar.cmd -Modo cpu` ou, só na janela atual:

```powershell
$env:MEDIA_PLAY_WHISPER_DEVICE="cpu"
$env:MEDIA_PLAY_WHISPER_COMPUTE_TYPE="int8"
.\start.cmd
```

### O computador é AMD

Use `requirements-cpu.txt` e as variáveis `MEDIA_PLAY_WHISPER_DEVICE=cpu` e `MEDIA_PLAY_WHISPER_COMPUTE_TYPE=int8`. Não configure `cuda` em uma GPU AMD.

### A primeira aula demora muito

Na primeira transcrição, o Whisper baixa o modelo e o Piper pode carregar a voz local pela primeira vez. Depois disso, o modelo fica em cache e as próximas execuções tendem a iniciar mais rápido.

### O servidor não inicia

Confira se o ambiente virtual existe:

```powershell
Test-Path .\.venv\Scripts\python.exe
```

Se retornar `False`, rode o `instalar.cmd` de novo (ou recrie-o seguindo a instalação manual). Os logs ficam em `.run/backend.out.log` e `.run/backend.err.log`.

## Desenvolvimento

Para executar o backend manualmente:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Depois acesse `http://127.0.0.1:8000`. A interface é HTML, CSS e JavaScript sem etapa de build.

## Licença e conteúdo

Defina aqui a licença do projeto antes de publicar o repositório. Vídeos, transcrições e traduções importados pertencem aos respectivos detentores de direitos; use o projeto somente com conteúdo que você tem permissão para processar.

## Créditos

O projeto foi idealizado e concebido por [Eduardo Ramos](https://github.com/DuXisXl).

A partir da versão **v1.1**, [Ruan Vieira](https://github.com/RuanV-S) passou a desenvolver e aprimorar o projeto, contribuindo para sua evolução contínua.
