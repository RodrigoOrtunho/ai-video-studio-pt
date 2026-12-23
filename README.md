# AI Video Studio PT

Uma janela em português para preparar clipes com **Wan 2.2 TI2V 5B** no ComfyUI local. Descreva uma cena, escolha o enquadramento e exporte o fluxo em JSON ou envie o pedido à fila do ComfyUI. A foto inicial é opcional.

**Versão experimental.** A interface foi aberta no Windows e os testes automatizados usam uma API simulada. A renderização em GPU ainda precisa de validação. Não há medição de velocidade ou de consumo de VRAM.

## Experimente sem instalar modelos

1. Baixe o projeto em **Code → Download ZIP** e extraia a pasta.
2. Use Python 3.10 ou superior com Tkinter. No Windows, abra `iniciar.pyw` ou execute `python iniciar.pyw` na pasta extraída. A interface usa somente a biblioteca padrão.
3. Troque a cena de exemplo, escolha o formato e clique em **Exportar JSON**. O arquivo contém o grafo no formato da API, incluindo o texto e a semente. Ele não contém imagens ou pesos do modelo.

| Perfil | Horizontal | Quadros a 24 fps | Duração aproximada |
| --- | --- | ---: | ---: |
| Rascunho | 640 × 352 | 49 | 2,0 s |
| Intermediário | 832 × 480 | 81 | 3,4 s |
| HD | 1280 × 704 | 121 | 5,0 s |

O formato vertical inverte largura e altura. Comece em Rascunho para reduzir o número de pixels e quadros. O uso de memória também depende do ComfyUI e da GPU. O aplicativo não altera drivers nem configurações de memória.

## Gerar no seu computador

Abra o [ComfyUI](https://www.comfy.org/download) e siga o [guia oficial do Wan 2.2 5B](https://docs.comfy.org/tutorials/video/wan/wan2_2). O Studio procura estes arquivos diretamente nas pastas indicadas.

| Pasta dentro de models | Arquivo |
| --- | --- |
| diffusion_models | wan2.2_ti2v_5B_fp16.safetensors |
| text_encoders | umt5_xxl_fp8_e4m3fn_scaled.safetensors |
| vae | wan2.2_vae.safetensors |

1. Confira a porta na janela do servidor. Use 8000 ou ajuste para a porta exibida, por exemplo 8188. O endereço fica restrito a `127.0.0.1`.
2. Para animar uma foto, copie-a para a pasta `input` do ComfyUI e informe apenas o nome, como `produto.png`. Deixe em branco para gerar a partir de texto. O texto segue diretamente para o modelo, sem tradução automática.
3. Clique em **Verificar** para conferir os nós e nomes dos modelos. Essa verificação não avalia a memória disponível ou o conteúdo da foto.
4. Clique em **Gerar vídeo** uma vez. **Consultar** mostra o último pedido desta sessão. Acompanhe pedidos anteriores no histórico do ComfyUI. Fechar a janela não cancela a fila.
5. Procure o MP4 sem áudio na pasta `output/video` do ComfyUI, com prefixo `StudioPT`.

Se a conexão falhar, confirme a porta e se o servidor está aberto. Se faltar um nó, confira se o modelo de exemplo 5B funciona em sua versão do ComfyUI. Em caso de falta de memória, feche outros programas que usam a GPU e tente o perfil menor.

## Terminal e automação

Os comandos abaixo funcionam na pasta do projeto. O comando com `--enviar` inicia uma geração e imprime o identificador do pedido. Sem essa opção, o comando com texto apenas imprime o fluxo. Para repetir os parâmetros, especifique a mesma semente.

```sh
python studio.py --verificar --porta 8000
python studio.py --prompt "Luz da manhã atravessa a janela" --vertical --seed 42
python studio.py --prompt "A câmera se aproxima" --foto produto.png --enviar
python studio.py --status ID_DO_PEDIDO
```

A linha de comando permite automação por ferramentas locais. Não inclui conectores do Claude ou ChatGPT, contas, modelos nem serviços pagos.

## Contribua

Execute `python -m unittest -v`. Os testes usam um servidor temporário de loopback e dispensam GPU. Para relatar uma geração real, abra uma issue com a versão do ComfyUI, GPU, memória, perfil, tempo e resultado. Remova caminhos pessoais e informações privadas de qualquer registro.

Referência técnica do [fluxo oficial 5B](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_wan2_2_5B_ti2v.json). Projeto independente sob licença MIT. Os modelos e programas externos têm suas próprias licenças.
