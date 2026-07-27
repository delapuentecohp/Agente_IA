"""
reportes.py - Módulo de generación de reportes en Excel
Generación de análisis y reportes de inventario
"""

import pandas as pd
import os
from datetime import datetime
from typing import Optional, List


class GeneradorReportes:
    """
    Generador de reportes de inventario en formato Excel
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        Inicializa el generador de reportes
        
        Args:
            df: DataFrame con el inventario
        """
        self.df = df
    
    def generar_reporte_reabastecimiento(self, 
                                        ruta_salida: str,
                                        stock_minimo: Optional[int] = None) -> str:
        """
        Genera reporte de productos que necesitan reabastecimiento
        
        Args:
            ruta_salida: Ruta del archivo Excel de salida
            stock_minimo: Stock mínimo personalizado (opcional)
        
        Returns:
            str: Ruta del archivo generado
        """
        # Crear Excel writer
        directorio = os.path.dirname(ruta_salida)
        if directorio and not os.path.exists(directorio):
            os.makedirs(directorio)
        
        with pd.ExcelWriter(ruta_salida, engine='openpyxl') as writer:
            
            # ==================== HOJA 1: RESUMEN EJECUTIVO ====================
            resumen_data = {}
            
            # Calcular métricas
            if 'stock' in self.df.columns and 'stock_minimo' in self.df.columns:
                df_reabastecer = self.df[self.df['stock'] < self.df['stock_minimo']].copy()
                
                if stock_minimo is not None:
                    df_reabastecer = self.df[self.df['stock'] < stock_minimo].copy()
            else:
                df_reabastecer = pd.DataFrame()
            
            total_productos = len(self.df)
            productos_a_reordenar = len(df_reabastecer)
            porcentaje_critico = (productos_a_reordenar / total_productos * 100) if total_productos > 0 else 0
            
            # Calcular costo estimado
            if 'precio' in df_reabastecer.columns and 'stock_minimo' in df_reabastecer.columns:
                df_reabastecer['cantidad_a_ordenar'] = (df_reabastecer['stock_minimo'] * 2 - df_reabastecer['stock'])
                df_reabastecer['costo_estimado'] = df_reabastecer['cantidad_a_ordenar'] * df_reabastecer['precio']
                costo_total = df_reabastecer['costo_estimado'].sum()
            else:
                costo_total = 0
            
            resumen = {
                'Métrica': ['Total de Productos', 'Productos a Reordenar', 
                           'Porcentaje Crítico', 'Costo Estimado Total'],
                'Valor': [total_productos, productos_a_reordenar, 
                         f'{porcentaje_critico:.1f}%', f'${costo_total:,.2f}']
            }
            
            df_resumen = pd.DataFrame(resumen)
            df_resumen.to_excel(writer, sheet_name='Resumen Ejecutivo', index=False)
            
            # ==================== HOJA 2: DETALLE POR PRODUCTO ====================
            if not df_reabastecer.empty:
                # Seleccionar columnas relevantes
                columnas_detalle = ['nombre', 'categoria', 'stock', 'stock_minimo']
                if 'precio' in df_reabastecer.columns:
                    columnas_detalle.append('precio')
                if 'proveedor' in df_reabastecer.columns:
                    columnas_detalle.append('proveedor')
                
                columnas_detalle.extend(['cantidad_a_ordenar', 'costo_estimado'])
                
                # Calcular prioridad
                df_reabastecer['prioridad'] = df_reabastecer.apply(
                    lambda row: 'ALTA' if row['stock'] < row['stock_minimo'] * 0.5 
                    else 'MEDIA' if row['stock'] < row['stock_minimo'] * 0.75 
                    else 'BAJA', axis=1
                )
                
                # Ordenar por prioridad y cantidad a ordenar
                df_detalle = df_reabastecer.sort_values(
                    by=['prioridad', 'cantidad_a_ordenar'], 
                    ascending=[True, False]
                )
                
                # Seleccionar solo columnas existentes
                columnas_existentes = [col for col in columnas_detalle if col in df_detalle.columns]
                df_detalle = df_detalle[columnas_existentes]
                
                df_detalle.to_excel(writer, sheet_name='Detalle Productos', index=False)
            else:
                df_vacio = pd.DataFrame({'Mensaje': ['No hay productos que necesiten reabastecimiento']})
                df_vacio.to_excel(writer, sheet_name='Detalle Productos', index=False)
            
            # ==================== HOJA 3: ANÁLISIS POR CATEGORÍA ====================
            if 'categoria' in self.df.columns:
                if not df_reabastecer.empty:
                    analisis_categoria = df_reabastecer.groupby('categoria').agg({
                        'nombre': 'count',
                        'cantidad_a_ordenar': 'sum',
                        'costo_estimado': 'sum'
                    }).rename(columns={
                        'nombre': 'Productos Críticos',
                        'cantidad_a_ordenar': 'Total a Reordenar',
                        'costo_estimado': 'Costo Total'
                    }).sort_values('Costo Total', ascending=False)
                else:
                    analisis_categoria = pd.DataFrame(columns=[
                        'Productos Críticos', 'Total a Reordenar', 'Costo Total'
                    ])
                
                analisis_categoria.to_excel(writer, sheet_name='Análisis por Categoría')
            
            # ==================== HOJA 4: RECOMENDACIONES ====================
            recomendaciones = []
            
            if productos_a_reordenar > 0:
                recomendaciones.append({
                    'Prioridad': 'INMEDIATA',
                    'Recomendación': f'Ordenar {productos_a_reordenar} productos con stock crítico',
                    'Impacto': f'Costo estimado: ${costo_total:,.2f}'
                })
            
            if 'categoria' in self.df.columns and not df_reabastecer.empty:
                categoria_mas_critica = df_reabastecer['categoria'].value_counts().idxmax()
                recomendaciones.append({
                    'Prioridad': 'ALTA',
                    'Recomendación': f'Revisar políticas de inventario para categoría: {categoria_mas_critica}',
                    'Impacto': 'Múltiples productos críticos en esta categoría'
                })
            
            if porcentaje_critico > 20:
                recomendaciones.append({
                    'Prioridad': 'MEDIA',
                    'Recomendación': 'Revisar proyecciones de demanda y ajustar stock mínimo',
                    'Impacto': f'{porcentaje_critico:.1f}% del inventario está crítico'
                })
            
            if recomendaciones:
                df_recomendaciones = pd.DataFrame(recomendaciones)
                df_recomendaciones.to_excel(writer, sheet_name='Recomendaciones', index=False)
            else:
                df_ok = pd.DataFrame({'Estado': ['✅ El inventario está en niveles óptimos']})
                df_ok.to_excel(writer, sheet_name='Recomendaciones', index=False)
        
        print(f"✅ Reporte de reabastecimiento generado: {ruta_salida}")
        return ruta_salida
    
    def generar_analisis_completo(self, 
                                 ruta_salida: str,
                                 categorias: Optional[List[str]] = None) -> str:
        """
        Genera análisis completo del inventario
        
        Args:
            ruta_salida: Ruta del archivo Excel de salida
            categorias: Lista de categorías a incluir (None = todas)
        
        Returns:
            str: Ruta del archivo generado
        """
        # Filtrar por categorías si se especifica
        df_trabajo = self.df.copy()
        if categorias and 'categoria' in df_trabajo.columns:
            df_trabajo = df_trabajo[df_trabajo['categoria'].isin(categorias)]
        
        # Crear Excel writer
        directorio = os.path.dirname(ruta_salida)
        if directorio and not os.path.exists(directorio):
            os.makedirs(directorio)
        
        with pd.ExcelWriter(ruta_salida, engine='openpyxl') as writer:
            
            # ==================== HOJA 1: RESUMEN GENERAL ====================
            resumen = {
                'Métrica': [
                    'Total de Productos',
                    'Total de Categorías' if 'categoria' in df_trabajo.columns else 'N/A',
                    'Stock Total',
                    'Valor Total del Inventario',
                    'Precio Promedio',
                    'Producto Más Caro',
                    'Producto Más Barato'
                ],
                'Valor': [
                    len(df_trabajo),
                    df_trabajo['categoria'].nunique() if 'categoria' in df_trabajo.columns else 'N/A',
                    df_trabajo['stock'].sum() if 'stock' in df_trabajo.columns else 0,
                    f"${(df_trabajo['stock'] * df_trabajo['precio']).sum():,.2f}" if 'stock' in df_trabajo.columns and 'precio' in df_trabajo.columns else 0,
                    f"${df_trabajo['precio'].mean():.2f}" if 'precio' in df_trabajo.columns else 0,
                    df_trabajo.loc[df_trabajo['precio'].idxmax(), 'nombre'] if 'precio' in df_trabajo.columns else 'N/A',
                    df_trabajo.loc[df_trabajo['precio'].idxmin(), 'nombre'] if 'precio' in df_trabajo.columns else 'N/A'
                ]
            }
            
            df_resumen = pd.DataFrame(resumen)
            df_resumen.to_excel(writer, sheet_name='Resumen General', index=False)
            
            # ==================== HOJA 2: ESTADÍSTICAS POR CATEGORÍA ====================
            if 'categoria' in df_trabajo.columns:
                stats_categoria = df_trabajo.groupby('categoria').agg({
                    'nombre': 'count',
                    'stock': ['sum', 'mean', 'min', 'max']
                }).round(2)
                
                if 'precio' in df_trabajo.columns:
                    stats_categoria['precio'] = df_trabajo.groupby('categoria')['precio'].agg(['mean', 'sum'])
                
                stats_categoria.columns = ['_'.join(col).strip() for col in stats_categoria.columns.values]
                stats_categoria = stats_categoria.rename(columns={
                    'nombre_count': 'Total Productos',
                    'stock_sum': 'Stock Total',
                    'stock_mean': 'Stock Promedio',
                    'stock_min': 'Stock Mínimo',
                    'stock_max': 'Stock Máximo'
                })
                
                stats_categoria.to_excel(writer, sheet_name='Estadísticas por Categoría')
            
            # ==================== HOJA 3: DISTRIBUCIÓN DE PRECIOS ====================
            if 'precio' in df_trabajo.columns:
                precio_stats = {
                    'Estadístico': ['Mínimo', 'Máximo', 'Promedio', 'Mediana', 'Desviación Estándar'],
                    'Valor': [
                        df_trabajo['precio'].min(),
                        df_trabajo['precio'].max(),
                        df_trabajo['precio'].mean(),
                        df_trabajo['precio'].median(),
                        df_trabajo['precio'].std()
                    ]
                }
                
                df_precio = pd.DataFrame(precio_stats)
                df_precio.to_excel(writer, sheet_name='Distribución de Precios', index=False)
            
            # ==================== HOJA 4: INVENTARIO COMPLETO ====================
            df_trabajo.to_excel(writer, sheet_name='Inventario Completo', index=False)
        
        print(f"✅ Análisis completo generado: {ruta_salida}")
        return ruta_salida
    
    def generar_reporte_productos_criticos(self,
                                         ruta_salida: str,
                                         stock_minimo: Optional[int] = None) -> str:
        """
        Genera reporte detallado de productos críticos
        
        Args:
            ruta_salida: Ruta del archivo Excel de salida
            stock_minimo: Stock mínimo personalizado
        
        Returns:
            str: Ruta del archivo generado
        """
        # Filtrar productos críticos
        if stock_minimo is not None:
            df_criticos = self.df[self.df['stock'] < stock_minimo].copy()
        elif 'stock_minimo' in self.df.columns:
            df_criticos = self.df[self.df['stock'] < self.df['stock_minimo']].copy()
        else:
            df_criticos = self.df[self.df['stock'] < 10].copy()  # Default: stock < 10
        
        # Crear directorio
        directorio = os.path.dirname(ruta_salida)
        if directorio and not os.path.exists(directorio):
            os.makedirs(directorio)
        
        # Calcular métricas adicionales
        if 'stock_minimo' in df_criticos.columns:
            df_criticos['diferencia_stock'] = df_criticos['stock_minimo'] - df_criticos['stock']
            df_criticos['dias_restantes'] = (df_criticos['stock'] / (df_criticos['stock_minimo'] / 30)).round(1)
        
        if 'precio' in df_criticos.columns and 'stock_minimo' in df_criticos.columns:
            df_criticos['inversion_reposicion'] = df_criticos['diferencia_stock'] * df_criticos['precio']
        
        # Ordenar por urgencia
        if 'diferencia_stock' in df_criticos.columns:
            df_criticos = df_criticos.sort_values('diferencia_stock', ascending=False)
        
        with pd.ExcelWriter(ruta_salida, engine='openpyxl') as writer:
            # Hoja principal
            df_criticos.to_excel(writer, sheet_name='Productos Críticos', index=False)
            
            # Hoja de resumen
            resumen = {
                'Total Productos Críticos': [len(df_criticos)],
                'Inversión Total Requerida': [f"${df_criticos['inversion_reposicion'].sum():,.2f}"] if 'inversion_reposicion' in df_criticos.columns else ['N/A'],
                'Diferencia Promedio de Stock': [f"{df_criticos['diferencia_stock'].mean():.1f}"] if 'diferencia_stock' in df_criticos.columns else ['N/A']
            }
            
            df_resumen = pd.DataFrame(resumen)
            df_resumen.to_excel(writer, sheet_name='Resumen', index=False)
        
        print(f"✅ Reporte de productos críticos generado: {ruta_salida}")
        return ruta_salida
    
    def generar_reporte_personalizado(self,
                                    ruta_salida: str,
                                    columnas: List[str],
                                    filtros: Optional[dict] = None) -> str:
        """
        Genera reporte personalizado con columnas y filtros específicos
        
        Args:
            ruta_salida: Ruta del archivo Excel
            columnas: Lista de columnas a incluir
            filtros: Diccionario de filtros {columna: valor}
        
        Returns:
            str: Ruta del archivo generado
        """
        df_reporte = self.df.copy()
        
        # Aplicar filtros
        if filtros:
            for columna, valor in filtros.items():
                if columna in df_reporte.columns:
                    df_reporte = df_reporte[df_reporte[columna] == valor]
        
        # Seleccionar columnas
        columnas_existentes = [col for col in columnas if col in df_reporte.columns]
        df_reporte = df_reporte[columnas_existentes]
        
        # Crear directorio
        directorio = os.path.dirname(ruta_salida)
        if directorio and not os.path.exists(directorio):
            os.makedirs(directorio)
        
        # Guardar
        df_reporte.to_excel(ruta_salida, index=False, engine='openpyxl')
        
        print(f"✅ Reporte personalizado generado: {ruta_salida}")
        return ruta_salida