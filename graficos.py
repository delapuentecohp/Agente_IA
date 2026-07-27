"""
graficos.py - Módulo de generación de gráficos
Visualización de datos del inventario
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from datetime import datetime
from typing import Optional


class GeneradorGraficos:
    """
    Generador de gráficos para visualización del inventario
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        Inicializa el generador de gráficos
        
        Args:
            df: DataFrame con el inventario
        """
        self.df = df
        self.ultimo_grafico = None
        
        # Configurar estilo
        plt.style.use('seaborn-v0_8-darkgrid')
        sns.set_palette("husl")
    
    def grafico_stock_por_categoria(self) -> plt.Figure:
        """
        Genera gráfico de barras de stock por categoría
        
        Returns:
            plt.Figure: Figura de matplotlib
        """
        if 'categoria' not in self.df.columns or 'stock' not in self.df.columns:
            raise ValueError("El DataFrame debe tener columnas 'categoria' y 'stock'")
        
        # Agrupar por categoría
        stock_categoria = self.df.groupby('categoria')['stock'].sum().sort_values(ascending=False)
        
        # Crear figura
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Crear gráfico de barras
        barras = ax.bar(range(len(stock_categoria)), stock_categoria.values, 
                       color=plt.cm.Set3(range(len(stock_categoria))), alpha=0.8)
        
        # Configurar ejes
        ax.set_xticks(range(len(stock_categoria)))
        ax.set_xticklabels(stock_categoria.index, rotation=45, ha='right')
        ax.set_ylabel('Cantidad de Unidades', fontsize=12, fontweight='bold')
        ax.set_xlabel('Categoría', fontsize=12, fontweight='bold')
        ax.set_title('📦 Stock Total por Categoría', fontsize=14, fontweight='bold', pad=20)
        
        # Agregar valores en las barras
        for barra, valor in zip(barras, stock_categoria.values):
            ax.text(barra.get_x() + barra.get_width()/2, barra.get_height() + 0.5,
                   f'{valor:,}', ha='center', va='bottom', fontsize=9)
        
        plt.tight_layout()
        self.ultimo_grafico = fig
        
        return fig
    
    def grafico_stock_critico(self) -> plt.Figure:
        """
        Genera gráfico de productos con stock crítico
        
        Returns:
            plt.Figure: Figura de matplotlib
        """
        if 'stock' not in self.df.columns or 'stock_minimo' not in self.df.columns:
            raise ValueError("El DataFrame debe tener columnas 'stock' y 'stock_minimo'")
        
        # Filtrar productos con stock crítico
        df_critico = self.df[self.df['stock'] < self.df['stock_minimo']].copy()
        
        if df_critico.empty:
            # Crear gráfico vacío con mensaje
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.text(0.5, 0.5, '✅ No hay productos con stock crítico', 
                   ha='center', va='center', fontsize=16, transform=ax.transAxes)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')
            self.ultimo_grafico = fig
            return fig
        
        # Calcular diferencia
        df_critico['diferencia'] = df_critico['stock_minimo'] - df_critico['stock']
        
        # Ordenar por diferencia
        df_critico = df_critico.sort_values('diferencia', ascending=False).head(15)
        
        # Crear figura
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Crear gráfico de barras horizontales
        y_pos = range(len(df_critico))
        colores = ['red' if diff > 10 else 'orange' if diff > 5 else 'yellow' 
                  for diff in df_critico['diferencia']]
        
        barras = ax.barh(y_pos, df_critico['diferencia'], color=colores, alpha=0.8, edgecolor='black')
        
        # Configurar ejes
        ax.set_yticks(y_pos)
        ax.set_yticklabels(df_critico['nombre'], fontsize=10)
        ax.set_xlabel('Unidades faltantes para stock mínimo', fontsize=12, fontweight='bold')
        ax.set_title('️ Productos con Stock Crítico', fontsize=14, fontweight='bold', pad=20)
        
        # Agregar valores en las barras
        for i, (barra, row) in enumerate(zip(barras, df_critico.itertuples())):
            ax.text(barra.get_width() + 0.5, barra.get_y() + barra.get_height()/2,
                   f'Stock: {row.stock}/{row.stock_minimo}', 
                   va='center', fontsize=9, fontweight='bold')
        
        # Invertir eje Y para que el primero esté arriba
        ax.invert_yaxis()
        
        plt.tight_layout()
        self.ultimo_grafico = fig
        
        return fig
    
    def grafico_distribucion_precios(self) -> plt.Figure:
        """
        Genera histograma de distribución de precios
        
        Returns:
            plt.Figure: Figura de matplotlib
        """
        if 'precio' not in self.df.columns:
            raise ValueError("El DataFrame debe tener columna 'precio'")
        
        # Crear figura
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # Histograma
        axes[0].hist(self.df['precio'], bins=20, color='skyblue', edgecolor='black', alpha=0.7)
        axes[0].axvline(self.df['precio'].mean(), color='red', linestyle='--', linewidth=2, 
                       label=f'Media: ${self.df["precio"].mean():.2f}')
        axes[0].set_xlabel('Precio ($)', fontsize=12, fontweight='bold')
        axes[0].set_ylabel('Cantidad de Productos', fontsize=12, fontweight='bold')
        axes[0].set_title('📊 Distribución de Precios', fontsize=14, fontweight='bold')
        axes[0].legend()
        
        # Boxplot
        axes[1].boxplot(self.df['precio'], vert=False, patch_artist=True)
        axes[1].set_xlabel('Precio ($)', fontsize=12, fontweight='bold')
        axes[1].set_title('📦 Boxplot de Precios', fontsize=14, fontweight='bold')
        axes[1].axvline(self.df['precio'].median(), color='green', linestyle='--', 
                       linewidth=2, label=f'Mediana: ${self.df["precio"].median():.2f}')
        axes[1].legend()
        
        plt.tight_layout()
        self.ultimo_grafico = fig
        
        return fig
    
    def grafico_top_productos_stock(self) -> plt.Figure:
        """
        Genera gráfico de top 10 productos por stock
        
        Returns:
            plt.Figure: Figura de matplotlib
        """
        if 'stock' not in self.df.columns or 'nombre' not in self.df.columns:
            raise ValueError("El DataFrame debe tener columnas 'stock' y 'nombre'")
        
        # Obtener top 10
        top_productos = self.df.nlargest(10, 'stock')[['nombre', 'stock']]
        
        # Crear figura
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Crear gráfico de barras horizontales
        y_pos = range(len(top_productos))
        barras = ax.barh(y_pos, top_productos['stock'], color='steelblue', alpha=0.8, edgecolor='black')
        
        # Configurar ejes
        ax.set_yticks(y_pos)
        ax.set_yticklabels(top_productos['nombre'], fontsize=10)
        ax.set_xlabel('Cantidad en Stock', fontsize=12, fontweight='bold')
        ax.set_title(' Top 10 Productos con Mayor Stock', fontsize=14, fontweight='bold', pad=20)
        
        # Agregar valores en las barras
        for barra, valor in zip(barras, top_productos['stock']):
            ax.text(barra.get_width() + 0.5, barra.get_y() + barra.get_height()/2,
                   f'{valor:,}', va='center', fontsize=10, fontweight='bold')
        
        # Invertir eje Y
        ax.invert_yaxis()
        
        plt.tight_layout()
        self.ultimo_grafico = fig
        
        return fig
    
    def grafico_valor_inventario_categoria(self) -> plt.Figure:
        """
        Genera gráfico del valor del inventario por categoría
        
        Returns:
            plt.Figure: Figura de matplotlib
        """
        if 'categoria' not in self.df.columns or 'stock' not in self.df.columns or 'precio' not in self.df.columns:
            raise ValueError("El DataFrame debe tener columnas 'categoria', 'stock' y 'precio'")
        
        # Calcular valor por producto
        self.df['valor_inventario'] = self.df['stock'] * self.df['precio']
        
        # Agrupar por categoría
        valor_categoria = self.df.groupby('categoria')['valor_inventario'].sum().sort_values(ascending=False)
        
        # Crear figura
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Crear gráfico de pastel
        wedges, texts, autotexts = ax.pie(valor_categoria.values, labels=valor_categoria.index,
                                           autopct=lambda p: f'${p/100*valor_categoria.sum():,.0f}\n({p:.1f}%)',
                                           startangle=90, shadow=True, textprops={'fontsize': 9})
        
        # Estilizar
        ax.set_title(' Valor del Inventario por Categoría', fontsize=14, fontweight='bold', pad=20)
        
        # Mejorar legibilidad
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
        
        plt.tight_layout()
        self.ultimo_grafico = fig
        
        return fig
    
    def grafico_stock_vs_minimo(self) -> plt.Figure:
        """
        Genera gráfico comparativo de stock actual vs stock mínimo
        
        Returns:
            plt.Figure: Figura de matplotlib
        """
        if 'stock' not in self.df.columns or 'stock_minimo' not in self.df.columns or 'nombre' not in self.df.columns:
            raise ValueError("El DataFrame debe tener columnas 'stock', 'stock_minimo' y 'nombre'")
        
        # Seleccionar muestra (máximo 20 productos)
        df_sample = self.df.head(20).copy()
        
        # Crear figura
        fig, ax = plt.subplots(figsize=(14, 8))
        
        x = range(len(df_sample))
        width = 0.35
        
        # Barras de stock actual
        barras1 = ax.bar([i - width/2 for i in x], df_sample['stock'], width, 
                        label='Stock Actual', color='steelblue', alpha=0.8)
        
        # Barras de stock mínimo
        barras2 = ax.bar([i + width/2 for i in x], df_sample['stock_minimo'], width,
                        label='Stock Mínimo', color='coral', alpha=0.8)
        
        # Configurar ejes
        ax.set_xticks(x)
        ax.set_xticklabels(df_sample['nombre'], rotation=45, ha='right', fontsize=8)
        ax.set_ylabel('Cantidad', fontsize=12, fontweight='bold')
        ax.set_title('📊 Stock Actual vs Stock Mínimo', fontsize=14, fontweight='bold', pad=20)
        ax.legend()
        
        plt.tight_layout()
        self.ultimo_grafico = fig
        
        return fig
    
    def guardar_grafico(self, ruta_archivo: str, dpi: int = 300):
        """
        Guarda el último gráfico generado en un archivo
        
        Args:
            ruta_archivo: Ruta completa del archivo a guardar
            dpi: Resolución del gráfico (default: 300)
        """
        if self.ultimo_grafico is None:
            raise ValueError("No hay ningún gráfico generado para guardar")
        
        # Crear directorio si no existe
        directorio = os.path.dirname(ruta_archivo)
        if directorio and not os.path.exists(directorio):
            os.makedirs(directorio)
        
        # Guardar
        self.ultimo_grafico.savefig(ruta_archivo, dpi=dpi, bbox_inches='tight')
        print(f"✅ Gráfico guardado en: {ruta_archivo}")
    
    def generar_todos_los_graficos(self, directorio_salida: str = "pruebas_resultados"):
        """
        Genera y guarda todos los gráficos disponibles
        
        Args:
            directorio_salida: Directorio donde se guardarán los gráficos
        """
        # Crear directorio
        os.makedirs(directorio_salida, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        
        # Lista de gráficos a generar
        graficos = [
            ("stock_por_categoria", self.grafico_stock_por_categoria),
            ("stock_critico", self.grafico_stock_critico),
            ("distribucion_precios", self.grafico_distribucion_precios),
            ("top_productos_stock", self.grafico_top_productos_stock),
            ("valor_inventario_categoria", self.grafico_valor_inventario_categoria),
        ]
        
        # Generar cada gráfico
        for nombre, funcion in graficos:
            try:
                funcion()
                ruta = os.path.join(directorio_salida, f"grafico_{nombre}_{timestamp}.png")
                self.guardar_grafico(ruta)
            except Exception as e:
                print(f"⚠️ Error al generar {nombre}: {str(e)}")
        
        print(f"\n✅ Todos los gráficos generados en: {directorio_salida}")