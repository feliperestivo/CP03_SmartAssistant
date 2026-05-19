# CP03 - Smart Assistant

## Integrantes

- Felipe Restivo - RM570712
- Rodger Rios - RM571438
- Maykon Lima - RM574022
- Gabriel Zappelloni - RM572060
- Kenichi Yamamoto - RM569815

## Sobre o projeto

Esse projeto foi feito para o Checkpoint 03 da disciplina de Prompt Engineering e Inteligência Artificial.

A ideia foi criar um assistente inteligente em Python para atendimento em um domínio de e-commerce. O assistente recebe uma mensagem do usuário, verifica se ela é segura, classifica o tipo da solicitação, processa as informações principais e gera uma resposta final.

O projeto usa um modelo LLM pela API do Ollama Cloud, sem precisar baixar modelo localmente.

## Objetivo

O objetivo principal do projeto é montar um assistente que consiga:

- receber mensagens de usuários;
- classificar a solicitação;
- identificar urgência e tema;
- processar a mensagem em etapas;
- retornar respostas estruturadas em JSON;
- bloquear tentativas de prompt injection;
- gerar métricas e gráficos de avaliação.

## Tecnologias usadas

- Python
- Ollama API
- python-dotenv
- pydantic
- pandas
- matplotlib
- tiktoken

## Modelo usado

O modelo configurado no projeto é:

```txt
gpt-oss:120b
