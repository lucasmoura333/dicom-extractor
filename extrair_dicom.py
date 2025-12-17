# -*- coding: utf-8 -*-
"""
================================================================================
EXTRATOR DE IMAGENS DICOM PARA EXTRAÇÃO DE EXAMES
================================================================================
Script para extração de imagens médicas DICOM com documentação completa
para uso médico e análise de exames.

Funcionalidades:
- Extração de todas as imagens DICOM do CD
- Cálculo de hash SHA256 para integridade
- Geração de PDF documentado com metadados completos
- Tratamento de arquivos multiframe com separadores claros
- Exportação de imagens individuais em PNG (sem perda)

Data: 17/12/2025
================================================================================
"""

import os
import sys
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import warnings

# Suprimir warnings de PIL
warnings.filterwarnings('ignore')

try:
    import pydicom
    from pydicom.pixel_data_handlers.util import apply_voi_lut
except ImportError:
    print("ERRO: pydicom não instalado. Execute: pip install pydicom")
    sys.exit(1)

try:
    import numpy as np
except ImportError:
    print("ERRO: numpy não instalado. Execute: pip install numpy")
    sys.exit(1)

try:
    from PIL import Image
except ImportError:
    print("ERRO: Pillow não instalado. Execute: pip install pillow")
    sys.exit(1)

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm, mm
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
    from reportlab.lib.colors import black, gray, darkblue, red
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
        Table, TableStyle, PageBreak, KeepTogether
    )
    from reportlab.lib import colors
except ImportError:
    print("ERRO: reportlab não instalado. Execute: pip install reportlab")
    sys.exit(1)


# ================================================================================
# CONFIGURAÇÕES - Ajuste conforme a estrutura do seu CD DICOM
# ================================================================================

# Diretório base (pasta onde está o script ou raiz do CD)
BASE_DIR = Path(__file__).parent

# Estrutura padrão Philips: DICOM/PT######/ST######/
# Se seu CD tem estrutura diferente, ajuste DICOM_DIR abaixo
# Exemplos:
#   - CD montado em D:/ -> DICOM_DIR = Path("D:/") / "DICOM" / "PT000001" / "ST000001"
#   - Estrutura customizada -> DICOM_DIR = BASE_DIR / "caminho" / "para" / "series"
DICOM_DIR = BASE_DIR / "DICOM" / "PT000001" / "ST000001"

# Diretório de saída (onde serão salvos os resultados)
OUTPUT_DIR = BASE_DIR / "EXTRACAO_EXAMES"

# Nome da pasta com imagens PNG exportadas
IMAGES_DIR = OUTPUT_DIR / "imagens"

# Nomes dos arquivos gerados (não precisa alterar)
PDF_FILENAME = "EXAME_EXTRAIDO.pdf"  # Será renomeado com nome do paciente
HASH_FILENAME = "HASHES_INTEGRIDADE.txt"


# ================================================================================
# FUNÇÕES UTILITÁRIAS
# ================================================================================

def calcular_sha256(filepath: Path) -> str:
    """Calcula hash SHA256 de um arquivo."""
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def formatar_data_dicom(data_str: str) -> str:
    """Converte data DICOM (YYYYMMDD) para formato brasileiro (DD/MM/AAAA)."""
    if not data_str or len(data_str) < 8:
        return "Não disponível"
    try:
        return f"{data_str[6:8]}/{data_str[4:6]}/{data_str[0:4]}"
    except:
        return data_str


def formatar_hora_dicom(hora_str: str) -> str:
    """Converte hora DICOM (HHMMSS.ffffff) para formato legível (HH:MM:SS)."""
    if not hora_str or len(hora_str) < 6:
        return "Não disponível"
    try:
        return f"{hora_str[0:2]}:{hora_str[2:4]}:{hora_str[4:6]}"
    except:
        return hora_str


def obter_valor_dicom(ds, tag: str, default: str = "Não disponível") -> str:
    """Obtém valor de uma tag DICOM de forma segura."""
    try:
        valor = getattr(ds, tag, None)
        if valor is None or str(valor).strip() == "":
            return default
        return str(valor).strip()
    except:
        return default


def normalizar_imagem(pixel_array: np.ndarray, ds=None) -> np.ndarray:
    """Normaliza array de pixels para 8-bit com ajuste de contraste."""
    # Aplicar VOI LUT se disponível (window/level)
    if ds is not None:
        try:
            pixel_array = apply_voi_lut(pixel_array, ds)
        except:
            pass
    
    # Converter para float para manipulação
    img = pixel_array.astype(float)
    
    # Normalizar para 0-255
    img_min = img.min()
    img_max = img.max()
    
    if img_max - img_min > 0:
        img = (img - img_min) / (img_max - img_min) * 255.0
    else:
        img = np.zeros_like(img)
    
    return img.astype(np.uint8)


def dicom_para_imagem(ds, frame_index: int = 0) -> Optional[Image.Image]:
    """Converte dataset DICOM para imagem PIL."""
    try:
        pixel_array = ds.pixel_array
        
        # Se multiframe, pegar o frame específico
        if len(pixel_array.shape) == 3 and pixel_array.shape[0] > 1:
            # Verificar se é RGB ou multiframe grayscale
            if hasattr(ds, 'SamplesPerPixel') and ds.SamplesPerPixel == 3:
                # RGB
                img_array = normalizar_imagem(pixel_array, ds)
            else:
                # Multiframe grayscale
                img_array = normalizar_imagem(pixel_array[frame_index], ds)
        elif len(pixel_array.shape) == 3 and pixel_array.shape[2] == 3:
            # RGB image
            img_array = normalizar_imagem(pixel_array, ds)
        else:
            # Grayscale
            img_array = normalizar_imagem(pixel_array, ds)
        
        # Converter para PIL Image
        if len(img_array.shape) == 2:
            return Image.fromarray(img_array, mode='L')
        else:
            return Image.fromarray(img_array, mode='RGB')
    
    except Exception as e:
        print(f"  AVISO: Erro ao converter imagem: {e}")
        return None


def contar_frames(ds) -> int:
    """Conta número de frames em um arquivo DICOM."""
    try:
        pixel_array = ds.pixel_array
        if len(pixel_array.shape) == 3:
            # Verificar se é multiframe ou RGB
            if hasattr(ds, 'SamplesPerPixel') and ds.SamplesPerPixel == 3:
                return 1  # RGB single frame
            if hasattr(ds, 'NumberOfFrames'):
                return int(ds.NumberOfFrames)
            return pixel_array.shape[0]
        return 1
    except:
        return 1


# ================================================================================
# CLASSE PRINCIPAL
# ================================================================================

class ExtratorDICOM:
    """Classe principal para extração de imagens DICOM."""
    
    def __init__(self):
        self.arquivos_dicom: List[Dict[str, Any]] = []
        self.metadados_estudo: Dict[str, str] = {}
        self.hashes: List[Dict[str, str]] = []
        self.imagens_extraidas: List[Dict[str, Any]] = []
        self.total_frames = 0
        
    def descobrir_arquivos(self) -> List[Path]:
        """Descobre todos os arquivos DICOM no diretório."""
        arquivos = []
        
        # Buscar arquivos IM_0001 nas pastas SE######
        for pasta in sorted(DICOM_DIR.iterdir()):
            if pasta.is_dir() and pasta.name.startswith("SE"):
                for arquivo in pasta.iterdir():
                    if arquivo.name.startswith("IM_"):
                        arquivos.append(arquivo)
        
        print(f"Encontrados {len(arquivos)} arquivos DICOM de imagem")
        return sorted(arquivos)
    
    def extrair_metadados_estudo(self, ds) -> None:
        """Extrai metadados do estudo do primeiro arquivo DICOM."""
        self.metadados_estudo = {
            # Paciente
            "nome_paciente": obter_valor_dicom(ds, "PatientName", "PACIENTE NÃO IDENTIFICADO"),
            "id_paciente": obter_valor_dicom(ds, "PatientID"),
            "data_nascimento": formatar_data_dicom(obter_valor_dicom(ds, "PatientBirthDate", "")),
            "sexo": obter_valor_dicom(ds, "PatientSex"),
            
            # Estudo
            "data_estudo": formatar_data_dicom(obter_valor_dicom(ds, "StudyDate", "")),
            "hora_estudo": formatar_hora_dicom(obter_valor_dicom(ds, "StudyTime", "")),
            "descricao_estudo": obter_valor_dicom(ds, "StudyDescription"),
            "id_estudo": obter_valor_dicom(ds, "StudyID"),
            "accession_number": obter_valor_dicom(ds, "AccessionNumber"),
            
            # Instituição
            "instituicao": obter_valor_dicom(ds, "InstitutionName"),
            "endereco_instituicao": obter_valor_dicom(ds, "InstitutionAddress"),
            "departamento": obter_valor_dicom(ds, "InstitutionalDepartmentName"),
            "estacao": obter_valor_dicom(ds, "StationName"),
            
            # Equipamento
            "fabricante": obter_valor_dicom(ds, "Manufacturer"),
            "modelo": obter_valor_dicom(ds, "ManufacturerModelName"),
            "numero_serie": obter_valor_dicom(ds, "DeviceSerialNumber"),
            "versao_software": obter_valor_dicom(ds, "SoftwareVersions"),
            
            # Modalidade
            "modalidade": obter_valor_dicom(ds, "Modality"),
            
            # Médico
            "medico_referencia": obter_valor_dicom(ds, "ReferringPhysicianName"),
            "operador": obter_valor_dicom(ds, "OperatorsName"),
        }
    
    def processar_arquivos(self) -> None:
        """Processa todos os arquivos DICOM encontrados."""
        arquivos = self.descobrir_arquivos()
        
        if not arquivos:
            print("ERRO: Nenhum arquivo DICOM encontrado!")
            return
        
        print("\nProcessando arquivos DICOM...")
        
        for idx, arquivo in enumerate(arquivos, 1):
            print(f"  [{idx}/{len(arquivos)}] {arquivo.parent.name}/{arquivo.name}", end="")
            
            try:
                # Ler arquivo DICOM
                ds = pydicom.dcmread(str(arquivo))
                
                # Extrair metadados do estudo do primeiro arquivo
                if idx == 1:
                    self.extrair_metadados_estudo(ds)
                
                # Calcular hash
                hash_sha256 = calcular_sha256(arquivo)
                self.hashes.append({
                    "arquivo": f"{arquivo.parent.name}/{arquivo.name}",
                    "sha256": hash_sha256
                })
                
                # Contar frames
                num_frames = contar_frames(ds)
                is_multiframe = num_frames > 1
                
                print(f" - {num_frames} frame(s)")
                
                # Extrair metadados da série
                serie_info = {
                    "arquivo": arquivo,
                    "nome_pasta": arquivo.parent.name,
                    "descricao_serie": obter_valor_dicom(ds, "SeriesDescription"),
                    "numero_serie": obter_valor_dicom(ds, "SeriesNumber"),
                    "data_aquisicao": formatar_data_dicom(obter_valor_dicom(ds, "AcquisitionDate", "")),
                    "hora_aquisicao": formatar_hora_dicom(obter_valor_dicom(ds, "AcquisitionTime", "")),
                    "num_frames": num_frames,
                    "is_multiframe": is_multiframe,
                    "hash": hash_sha256,
                    "ds": ds
                }
                
                self.arquivos_dicom.append(serie_info)
                self.total_frames += num_frames
                
            except Exception as e:
                print(f" - ERRO: {e}")
        
        print(f"\nTotal: {len(self.arquivos_dicom)} arquivos, {self.total_frames} frames")
    
    def exportar_imagens_png(self) -> None:
        """Exporta todas as imagens para arquivos PNG."""
        print("\nExportando imagens PNG...")
        
        # Criar diretório de imagens
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        
        contador_serie = 0
        
        for arquivo_info in self.arquivos_dicom:
            contador_serie += 1
            ds = arquivo_info["ds"]
            num_frames = arquivo_info["num_frames"]
            is_multiframe = arquivo_info["is_multiframe"]
            nome_pasta = arquivo_info["nome_pasta"]
            
            for frame_idx in range(num_frames):
                # Gerar nome do arquivo
                if is_multiframe:
                    nome_png = f"SERIE_{contador_serie:02d}_MULTIFRAME_FRAME_{frame_idx+1:03d}.png"
                else:
                    nome_png = f"SERIE_{contador_serie:02d}_FRAME_001.png"
                
                caminho_png = IMAGES_DIR / nome_png
                
                # Converter e salvar
                img = dicom_para_imagem(ds, frame_idx)
                if img:
                    img.save(str(caminho_png), "PNG")
                    
                    self.imagens_extraidas.append({
                        "serie": contador_serie,
                        "frame": frame_idx + 1,
                        "total_frames": num_frames,
                        "is_multiframe": is_multiframe,
                        "caminho_png": caminho_png,
                        "nome_pasta": nome_pasta,
                        "descricao": arquivo_info["descricao_serie"],
                        "data_aquisicao": arquivo_info["data_aquisicao"],
                        "hora_aquisicao": arquivo_info["hora_aquisicao"],
                        "hash": arquivo_info["hash"]
                    })
                    
                    print(f"  Salvo: {nome_png}")
        
        print(f"\nTotal de {len(self.imagens_extraidas)} imagens PNG exportadas")
    
    def salvar_hashes(self) -> None:
        """Salva arquivo de hashes para verificação de integridade."""
        caminho_hash = OUTPUT_DIR / HASH_FILENAME
        
        with open(caminho_hash, "w", encoding="utf-8") as f:
            f.write("=" * 80 + "\n")
            f.write("REGISTRO DE INTEGRIDADE - HASHES SHA256\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Data de Geração: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
            f.write(f"Paciente: {self.metadados_estudo.get('nome_paciente', 'N/A')}\n")
            f.write(f"ID: {self.metadados_estudo.get('id_paciente', 'N/A')}\n\n")
            f.write("-" * 80 + "\n")
            f.write("ARQUIVOS DICOM ORIGINAIS:\n")
            f.write("-" * 80 + "\n\n")
            
            for h in self.hashes:
                f.write(f"Arquivo: {h['arquivo']}\n")
                f.write(f"SHA256:  {h['sha256']}\n\n")
            
            f.write("-" * 80 + "\n")
            f.write(f"Total de arquivos: {len(self.hashes)}\n")
            f.write("=" * 80 + "\n")
        
        print(f"\nArquivo de hashes salvo: {caminho_hash}")
    
    def gerar_pdf(self) -> None:
        """Gera o PDF documentado para análise de exames."""
        print("\nGerando PDF de extração...")
        
        # Nome do PDF baseado no paciente
        nome_paciente = self.metadados_estudo.get("nome_paciente", "PACIENTE").replace(" ", "_")
        nome_paciente = "".join(c for c in nome_paciente if c.isalnum() or c == "_")
        nome_pdf = f"EXAME_{nome_paciente}_EXTRAIDO.pdf"
        caminho_pdf = OUTPUT_DIR / nome_pdf
        
        # Criar documento
        doc = SimpleDocTemplate(
            str(caminho_pdf),
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        # Estilos
        estilos = getSampleStyleSheet()
        
        estilo_titulo = ParagraphStyle(
            'Titulo',
            parent=estilos['Heading1'],
            fontSize=18,
            alignment=TA_CENTER,
            spaceAfter=20,
            textColor=darkblue
        )
        
        estilo_subtitulo = ParagraphStyle(
            'Subtitulo',
            parent=estilos['Heading2'],
            fontSize=14,
            alignment=TA_CENTER,
            spaceAfter=15,
            textColor=black
        )
        
        estilo_secao = ParagraphStyle(
            'Secao',
            parent=estilos['Heading3'],
            fontSize=12,
            alignment=TA_LEFT,
            spaceBefore=15,
            spaceAfter=10,
            textColor=darkblue
        )
        
        estilo_normal = ParagraphStyle(
            'Normal',
            parent=estilos['Normal'],
            fontSize=10,
            alignment=TA_LEFT,
            spaceAfter=5
        )
        
        estilo_multiframe = ParagraphStyle(
            'Multiframe',
            parent=estilos['Normal'],
            fontSize=11,
            alignment=TA_CENTER,
            spaceBefore=10,
            spaceAfter=10,
            textColor=red,
            fontName='Helvetica-Bold'
        )
        
        estilo_rodape_img = ParagraphStyle(
            'RodapeImg',
            parent=estilos['Normal'],
            fontSize=8,
            alignment=TA_CENTER,
            textColor=gray
        )
        
        # Conteúdo do PDF
        elementos = []
        
        # ===== CAPA =====
        elementos.append(Paragraph("DOCUMENTO MÉDICO - EXTRAÇÃO DE CONTEÚDO", estilo_titulo))
        elementos.append(Spacer(1, 1*cm))
        
        elementos.append(Paragraph("═" * 50, estilo_normal))
        elementos.append(Spacer(1, 0.5*cm))
        
        # Dados do Paciente
        elementos.append(Paragraph("IDENTIFICAÇÃO DO PACIENTE", estilo_secao))
        
        dados_paciente = [
            ["Nome:", self.metadados_estudo.get("nome_paciente", "N/A")],
            ["ID/Prontuário:", self.metadados_estudo.get("id_paciente", "N/A")],
            ["Data de Nascimento:", self.metadados_estudo.get("data_nascimento", "N/A")],
            ["Sexo:", self.metadados_estudo.get("sexo", "N/A")],
        ]
        
        tabela_paciente = Table(dados_paciente, colWidths=[5*cm, 10*cm])
        tabela_paciente.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ]))
        elementos.append(tabela_paciente)
        elementos.append(Spacer(1, 0.5*cm))
        
        # Dados do Estudo
        elementos.append(Paragraph("INFORMAÇÕES DO EXAME", estilo_secao))
        
        dados_estudo = [
            ["Data do Exame:", self.metadados_estudo.get("data_estudo", "N/A")],
            ["Hora do Exame:", self.metadados_estudo.get("hora_estudo", "N/A")],
            ["Modalidade:", self.metadados_estudo.get("modalidade", "N/A")],
            ["Descrição:", self.metadados_estudo.get("descricao_estudo", "N/A")],
            ["ID do Estudo:", self.metadados_estudo.get("id_estudo", "N/A")],
            ["Número de Acesso:", self.metadados_estudo.get("accession_number", "N/A")],
        ]
        
        tabela_estudo = Table(dados_estudo, colWidths=[5*cm, 10*cm])
        tabela_estudo.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ]))
        elementos.append(tabela_estudo)
        elementos.append(Spacer(1, 0.5*cm))
        
        # Dados da Instituição
        elementos.append(Paragraph("INSTITUIÇÃO E EQUIPAMENTO", estilo_secao))
        
        dados_instituicao = [
            ["Instituição:", self.metadados_estudo.get("instituicao", "N/A")],
            ["Departamento:", self.metadados_estudo.get("departamento", "N/A")],
            ["Fabricante:", self.metadados_estudo.get("fabricante", "N/A")],
            ["Modelo:", self.metadados_estudo.get("modelo", "N/A")],
            ["Nº de Série:", self.metadados_estudo.get("numero_serie", "N/A")],
            ["Versão Software:", self.metadados_estudo.get("versao_software", "N/A")],
        ]
        
        tabela_inst = Table(dados_instituicao, colWidths=[5*cm, 10*cm])
        tabela_inst.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ]))
        elementos.append(tabela_inst)
        elementos.append(Spacer(1, 0.5*cm))
        
        # Profissionais
        elementos.append(Paragraph("PROFISSIONAIS", estilo_secao))
        
        dados_prof = [
            ["Médico Solicitante:", self.metadados_estudo.get("medico_referencia", "N/A")],
            ["Operador:", self.metadados_estudo.get("operador", "N/A")],
        ]
        
        tabela_prof = Table(dados_prof, colWidths=[5*cm, 10*cm])
        tabela_prof.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ]))
        elementos.append(tabela_prof)
        elementos.append(Spacer(1, 0.5*cm))
        
        # Resumo do Conteúdo
        elementos.append(Paragraph("CONTEÚDO DO DOCUMENTO", estilo_secao))
        
        dados_conteudo = [
            ["Arquivos DICOM:", str(len(self.arquivos_dicom))],
            ["Total de Imagens:", str(self.total_frames)],
            ["Séries com Multiframe:", str(sum(1 for a in self.arquivos_dicom if a["is_multiframe"]))],
        ]
        
        tabela_conteudo = Table(dados_conteudo, colWidths=[5*cm, 10*cm])
        tabela_conteudo.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ]))
        elementos.append(tabela_conteudo)
        elementos.append(Spacer(1, 1*cm))
        
        # Informações de Geração
        elementos.append(Paragraph("═" * 50, estilo_normal))
        elementos.append(Spacer(1, 0.3*cm))
        elementos.append(Paragraph(
            f"<b>Documento gerado em:</b> {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}",
            estilo_normal
        ))
        elementos.append(Paragraph(
            "<b>Fonte:</b> CD DICOM Original - Extração automatizada com preservação de integridade",
            estilo_normal
        ))
        elementos.append(Paragraph(
            "<b>Nota:</b> Os hashes SHA256 dos arquivos originais estão registrados no arquivo HASHES_INTEGRIDADE.txt",
            estilo_normal
        ))
        
        elementos.append(PageBreak())
        
        # ===== TABELA DE HASHES =====
        elementos.append(Paragraph("REGISTRO DE INTEGRIDADE DOS ARQUIVOS", estilo_titulo))
        elementos.append(Spacer(1, 0.5*cm))
        elementos.append(Paragraph(
            "Os hashes SHA256 abaixo permitem verificar a integridade dos arquivos DICOM originais. "
            "Qualquer alteração nos arquivos resultará em um hash diferente.",
            estilo_normal
        ))
        elementos.append(Spacer(1, 0.5*cm))
        
        # Cabeçalho da tabela de hashes
        dados_hash = [["Arquivo", "Hash SHA256"]]
        for h in self.hashes:
            # Quebrar hash em duas linhas para caber
            hash_formatado = h['sha256'][:32] + "\n" + h['sha256'][32:]
            dados_hash.append([h['arquivo'], hash_formatado])
        
        tabela_hash = Table(dados_hash, colWidths=[4*cm, 12*cm])
        tabela_hash.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Courier'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        elementos.append(tabela_hash)
        
        elementos.append(PageBreak())
        
        # ===== IMAGENS =====
        elementos.append(Paragraph("IMAGENS DO EXAME", estilo_titulo))
        elementos.append(Spacer(1, 0.5*cm))
        
        serie_atual = None
        multiframe_aberto = False
        
        for img_info in self.imagens_extraidas:
            serie = img_info["serie"]
            frame = img_info["frame"]
            total_frames = img_info["total_frames"]
            is_multiframe = img_info["is_multiframe"]
            
            # Verificar se mudou de série
            if serie != serie_atual:
                # Fechar multiframe anterior se estava aberto
                if multiframe_aberto:
                    elementos.append(Paragraph(
                        f"▶▶▶ MULTIFRAME FIM - Série {serie_atual:02d} ◀◀◀",
                        estilo_multiframe
                    ))
                    multiframe_aberto = False
                
                serie_atual = serie
                
                # Cabeçalho da série
                elementos.append(Spacer(1, 0.5*cm))
                elementos.append(Paragraph("═" * 50, estilo_normal))
                elementos.append(Paragraph(
                    f"SÉRIE {serie:02d} - {img_info['descricao'] if img_info['descricao'] != 'Não disponível' else img_info['nome_pasta']}",
                    estilo_secao
                ))
                elementos.append(Paragraph(
                    f"Pasta: {img_info['nome_pasta']} | "
                    f"Data Aquisição: {img_info['data_aquisicao']} {img_info['hora_aquisicao']}",
                    estilo_normal
                ))
                elementos.append(Paragraph(
                    f"SHA256: {img_info['hash'][:40]}...",
                    estilo_rodape_img
                ))
                elementos.append(Paragraph("═" * 50, estilo_normal))
                elementos.append(Spacer(1, 0.3*cm))
                
                # Abrir multiframe se necessário
                if is_multiframe:
                    elementos.append(Paragraph(
                        f"▶▶▶ MULTIFRAME INÍCIO - Série {serie:02d} ({total_frames} frames) ◀◀◀",
                        estilo_multiframe
                    ))
                    multiframe_aberto = True
            
            # Adicionar imagem
            try:
                caminho_img = str(img_info["caminho_png"])
                
                # Calcular tamanho da imagem (máximo 15cm de largura, 18cm de altura)
                img_pil = Image.open(caminho_img)
                largura_orig, altura_orig = img_pil.size
                
                max_largura = 15 * cm
                max_altura = 18 * cm
                
                ratio = min(max_largura / largura_orig, max_altura / altura_orig)
                largura_final = largura_orig * ratio
                altura_final = altura_orig * ratio
                
                img_rl = RLImage(caminho_img, width=largura_final, height=altura_final)
                
                # Legenda da imagem
                if is_multiframe:
                    legenda = f"Frame {frame} de {total_frames}"
                else:
                    legenda = f"Imagem única"
                
                elementos.append(KeepTogether([
                    img_rl,
                    Paragraph(legenda, estilo_rodape_img),
                    Spacer(1, 0.5*cm)
                ]))
                
            except Exception as e:
                elementos.append(Paragraph(f"[Erro ao carregar imagem: {e}]", estilo_normal))
        
        # Fechar último multiframe se estava aberto
        if multiframe_aberto:
            elementos.append(Paragraph(
                f"▶▶▶ MULTIFRAME FIM - Série {serie_atual:02d} ◀◀◀",
                estilo_multiframe
            ))
        
        # ===== RODAPÉ FINAL =====
        elementos.append(PageBreak())
        elementos.append(Paragraph("═" * 50, estilo_normal))
        elementos.append(Paragraph("FIM DO DOCUMENTO", estilo_titulo))
        elementos.append(Paragraph("═" * 50, estilo_normal))
        elementos.append(Spacer(1, 1*cm))
        
        elementos.append(Paragraph(
            f"<b>Total de páginas de imagens:</b> {len(self.imagens_extraidas)}",
            estilo_normal
        ))
        elementos.append(Paragraph(
            f"<b>Gerado em:</b> {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}",
            estilo_normal
        ))
        elementos.append(Paragraph(
            "<b>Origem:</b> CD DICOM - Extração automatizada",
            estilo_normal
        ))
        elementos.append(Spacer(1, 1*cm))
        elementos.append(Paragraph(
            "Este documento foi gerado automaticamente a partir dos arquivos DICOM originais. "
            "A integridade dos arquivos pode ser verificada através dos hashes SHA256 registrados.",
            estilo_normal
        ))
        
        # Construir PDF
        doc.build(elementos)
        
        print(f"\nPDF gerado: {caminho_pdf}")
        return caminho_pdf
    
    def executar(self) -> None:
        """Executa o processo completo de extração."""
        print("=" * 60)
        print("EXTRATOR DE IMAGENS DICOM PARA EXTRAÇÃO DE EXAMES")
        print("=" * 60)
        print(f"\nDiretório DICOM: {DICOM_DIR}")
        print(f"Diretório de saída: {OUTPUT_DIR}")
        print()
        
        # Criar diretório de saída
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
        # Processar arquivos
        self.processar_arquivos()
        
        if not self.arquivos_dicom:
            print("\nNenhum arquivo para processar. Abortando.")
            return
        
        # Exportar imagens PNG
        self.exportar_imagens_png()
        
        # Salvar hashes
        self.salvar_hashes()
        
        # Gerar PDF
        self.gerar_pdf()
        
        print("\n" + "=" * 60)
        print("EXTRAÇÃO CONCLUÍDA COM SUCESSO!")
        print("=" * 60)
        print(f"\nArquivos gerados em: {OUTPUT_DIR}")
        print(f"  - Imagens PNG: {IMAGES_DIR}")
        print(f"  - Hashes: {OUTPUT_DIR / HASH_FILENAME}")
        print(f"  - PDF: {OUTPUT_DIR}")


# ================================================================================
# EXECUÇÃO
# ================================================================================

if __name__ == "__main__":
    extrator = ExtratorDICOM()
    extrator.executar()
