# Conferência de faturas

Abra Piloto.html num navegador para rever oito movimentos fictícios. Não é necessário iniciar sessão. Selecione M04 ou M05 para ver o conflito. Em M03 pode editar e aprovar um pedido de documento. Nenhum email é enviado.

O botão de exportação guarda as decisões num ficheiro JSON. As alterações na página ficam em memória e desaparecem ao recarregar.

## Reproduzir a demonstração

Python 3.12 ou 3.13 com a biblioteca padrão.

```sh
python -B -m unittest -q
python -B reconciliar.py --db testes.sqlite
python -B painel.py --html exemplo.html
```

O caminho indicado para o HTML deve estar livre. Para outros dados, use duas tabelas CSV em UTF-8 com ponto e vírgula e a estrutura da pasta fixtures.

```sh
python painel.py --movimentos fixtures/movimentos.csv --faturas fixtures/faturas.csv --html revisao.html
```

## Limites

O exemplo considera débitos em euros com valor positivo. A referência vale 40 pontos, o montante 30, o fornecedor 20 e a data 10. Neste exemplo o pagamento tem de ocorrer entre 0 e 45 dias depois da emissão. A proposta exige 100 pontos e ausência de conflitos. As pontuações são regras de demonstração e não probabilidades.

Um movimento pode referir várias faturas na prática. Pagamentos fracionados, devoluções e associações múltiplas exigem outro modelo. Não existe acesso a bancos, serviços de email ou contabilidade. A base SQLite opcional guarda o resultado inicial. Para conservar a revisão manual, exporte o JSON no navegador.
