# DICOM Medical Image Extractor

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Author](https://img.shields.io/badge/Author-lucasmoura333-blue)](https://github.com/lucasmoura333)

Script Python para extração automatizada de imagens médicas DICOM de CDs de exames, gerando PDF documentado com metadados completos.

## 🎯 Motivação

Este projeto nasceu da **necessidade urgente de extrair imagens médicas para um familiar** de um CD físico (DICOM) que:
- ❌ **Não continha instruções claras** de como visualizar ou exportar as imagens
- ❌ **Incluía um software proprietário completamente obsoleto** (desenvolvido para Windows XP/Vista/7)
- ❌ **Interface mal otimizada e extremamente confusa**, dificultando até mesmo a visualização básica
- ❌ **Nenhuma funcionalidade de exportação** ou conversão para formatos modernos
- ❌ **Incompatível com sistemas operacionais modernos**


Diante dessas barreiras técnicas, criei esta solução automatizada que:
- ✅ Extrai **todas** as imagens do CD sem depender do software proprietário
- ✅ Gera PDF documentado com metadados completos e verificação de integridade
- ✅ Funciona em Windows, Linux.
- ✅ Totalmente gratuito e open-source

## ⚠️ Avisos Importantes

### Uso Médico
- **Este software NÃO substitui diagnóstico médico profissional**
- **As imagens extraídas são cópias digitais dos arquivos originais**
- **Os hashes SHA256 garantem integridade dos arquivos originais**
- **Consulte sempre um profissional médico qualificado para interpretação de exames**

### Responsabilidade
- O autor não se responsabiliza por uso inadequado das imagens
- Verifique sempre a integridade dos arquivos através dos hashes fornecidos
- Mantenha backup dos arquivos DICOM originais

## 📋 Funcionalidades

- ✅ Extração automática de imagens DICOM de CDs médicos
- ✅ Suporte a arquivos multiframe (cine loops/sequências)
- ✅ Geração de PDF documentado com metadados completos
- ✅ Cálculo de hashes SHA256 para verificação de integridade
- ✅ Exportação de imagens individuais em PNG (sem perda)
- ✅ Organização por séries com cabeçalhos descritivos
- ✅ Delimitadores visuais para sequências multiframe

## 🚀 Instalação

### Pré-requisitos
- Python 3.8 ou superior
- CD DICOM Philips Interventional Workspot (ou compatível)

### Dependências
```bash
pip install pydicom pillow reportlab numpy
```

### Download
```bash
git clone https://github.com/lucasmoura333/dicom-extractor.git
cd dicom-extractor
```

## 📖 Uso

### 1. Preparação
- Insira o CD DICOM no drive
- Copie o conteúdo para uma pasta local (ex: `C:\DICOM_CD\`)

### 2. Configuração (Opcional)

O script detecta automaticamente a estrutura do CD DICOM. Se necessário, ajuste as variáveis no início do arquivo `extrair_dicom.py`:

```python
# ================================================================================
# CONFIGURAÇÕES - Ajuste conforme sua estrutura de CD
# ================================================================================

# Diretório base (pasta onde está o script ou CD montado)
BASE_DIR = Path(__file__).parent

# Se seu CD tem estrutura diferente, ajuste aqui:
# Exemplo: DICOM_DIR = Path("D:/") / "DICOM" / "PT000001" / "ST000001"
DICOM_DIR = BASE_DIR / "DICOM" / "PT000001" / "ST000001"

# Pasta de saída para resultados
OUTPUT_DIR = BASE_DIR / "EXTRACAO_EXAMES"

# Nome da pasta com imagens PNG
IMAGES_DIR = OUTPUT_DIR / "imagens"
```

**Dica:** Para CDs com estrutura diferente, explore o CD e ajuste `DICOM_DIR` para apontar para a pasta que contém as subpastas `SE######` (séries de imagens).

### 3. Execução
```bash
python extrair_dicom.py
```

### 4. Resultados
O script criará a pasta `EXTRACAO_EXAMES/` com:
- `EXAME_[PACIENTE]_EXTRAIDO.pdf` - PDF completo documentado
- `HASHES_INTEGRIDADE.txt` - Hashes SHA256 dos arquivos originais
- `imagens/` - Todas as imagens extraídas em PNG

## 📁 Estrutura de Saída

```
EXTRACAO_EXAMES/
├── EXAME_PACIENTE_EXEMPLO_EXTRAIDO.pdf  # PDF principal
├── HASHES_INTEGRIDADE.txt               # Verificação de integridade
└── imagens/
    ├── SERIE_01_FRAME_001.png
    ├── SERIE_01_MULTIFRAME_FRAME_001.png
    ├── SERIE_01_MULTIFRAME_FRAME_002.png
    └── ...
```

## 🔍 Metadados Extraídos

O PDF inclui automaticamente todos os metadados disponíveis no DICOM:

### Página de Capa
- **Identificação do Paciente:** Nome, ID/Prontuário, Data de Nascimento, Sexo
- **Dados do Exame:** Data/Hora do estudo, Modalidade (XA, CT, MR, etc.), Descrição
- **Instituição:** Nome, Endereço, Departamento
- **Equipamento:** Fabricante, Modelo, Número de Série, Versão do Software
- **Profissionais:** Médico Solicitante, Operador do Equipamento
- **Resumo:** Total de arquivos, imagens e séries multiframe

### Registro de Integridade
- **Tabela completa** com hashes SHA256 de todos os arquivos DICOM originais
- Permite verificação forense da autenticidade dos arquivos

### Por Imagem
- Número da série e descrição
- Data/hora de aquisição específica
- Hash SHA256 do arquivo original
- Indicação de frame (para multiframe)

## 🎯 Tratamento de Multiframe

Para arquivos DICOM com múltiplos frames (cine loops):
```
▶▶▶ MULTIFRAME INÍCIO - Série 01 (15 frames) ◀◀◀
[Frame 1 de 15]
[Frame 2 de 15]
...
▶▶▶ MULTIFRAME FIM - Série 01 ◀◀◀
```

## 🛠️ Arquitetura do Script

### Classes Principais
- `ExtratorDICOM`: Classe principal que coordena todo o processo
- Métodos principais:
  - `descobrir_arquivos()`: Localiza arquivos DICOM
  - `extrair_metadados_estudo()`: Extrai informações do paciente/exame
  - `exportar_imagens_png()`: Converte DICOM para PNG
  - `gerar_pdf()`: Cria PDF documentado

### Dependências Técnicas
- **pydicom**: Leitura de arquivos DICOM
- **Pillow**: Processamento de imagens
- **reportlab**: Geração de PDF
- **numpy**: Manipulação de arrays de pixels

## 📊 Compatibilidade

### CDs Testados
- ✅ Philips Interventional Workspot v1.4.5
- ✅ Estrutura IHE PDI (Portable Data for Imaging)
- ✅ Modalidade XA (X-Ray Angiography)

### Sistemas Operacionais
- ✅ Windows 10/11
- ✅ Linux (CachyOS)

## 🔐 Segurança e Integridade

### Hashes SHA256
- Calculados para todos os arquivos DICOM originais
- Registrados no arquivo `HASHES_INTEGRIDADE.txt`
- Permitem verificação posterior da autenticidade

### Verificação de Integridade
```bash
# Para verificar um arquivo específico
certutil -hashfile ARQUIVO_DICOM hash SHA256

# Compare com o hash no HASHES_INTEGRIDADE.txt
```

## 🤝 Contribuição

Contribuições são bem-vindas! Para contribuir:

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

### Ideias para Contribuição
- Suporte a outras estruturas de CD DICOM
- Interface gráfica (GUI) para facilitar uso por não-programadores
- Suporte a outras modalidades (CT, MR, US, etc.)
- Otimização de processamento para CDs grandes
- Tradução para outros idiomas

## 📝 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 🙏 Agradecimentos

- Comunidade pydicom por bibliotecas robustas
- Philips Healthcare pela documentação técnica
- Profissionais médicos que inspiraram este projeto

## 📞 Suporte

Para questões técnicas ou relatórios de bugs:
1. Verifique se todas as dependências estão instaladas
2. Teste com um CD DICOM conhecido
3. Abra uma issue no GitHub com:
   - Versão do Python
   - Sistema operacional
   - Mensagem de erro completa
   - Estrutura do CD (sem dados sensíveis)

### Autor

**Lucas Moura**  
🔗 GitHub: [@lucasmoura333](https://github.com/lucasmoura333)

---

**Lembre-se:** Este software é uma ferramenta de extração de dados. Sempre consulte profissionais médicos qualificados para interpretação de exames médicos.
