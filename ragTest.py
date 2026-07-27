"""
ragTest.py - Agente RAG para consultas de inventario
Implementación con LangChain y OpenAI
"""

import os
import pandas as pd
from typing import Optional
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

try:
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    from langchain.chains import RetrievalQA
    from langchain.vectorstores import FAISS
    from langchain.text_splitter import CharacterTextSplitter
    from langchain.docstore.document import Document
    from langchain.prompts import PromptTemplate
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    print("️ LangChain no está instalado. Usando modo básico.")


class RAGAgent:
    """
    Agente RAG para consultas inteligentes sobre inventario
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        Inicializa el agente RAG
        
        Args:
            df: DataFrame con el inventario
        """
        self.df = df
        self.vector_store = None
        self.qa_chain = None
        
        # Configuración del modelo
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model_name = os.getenv("MODEL_NAME", "gpt-3.5-turbo")
        
        if not self.api_key:
            print("⚠️ OPENAI_API_KEY no configurada. Usando modo básico sin IA.")
        
        self._inicializar_rag()
    
    def _inicializar_rag(self):
        """Inicializa el sistema RAG con LangChain"""
        if not LANGCHAIN_AVAILABLE or not self.api_key:
            print("⚠️ Usando modo básico de consultas")
            return
        
        try:
            # Convertir DataFrame a documentos de texto
            documentos = self._df_a_documentos()
            
            # Crear embeddings
            embeddings = OpenAIEmbeddings(
                openai_api_key=self.api_key,
                model="text-embedding-ada-002"
            )
            
            # Crear vector store
            self.vector_store = FAISS.from_documents(documentos, embeddings)
            
            # Configurar el modelo de lenguaje
            llm = ChatOpenAI(
                openai_api_key=self.api_key,
                model_name=self.model_name,
                temperature=0.7
            )
            
            # Prompt personalizado para inventario
            prompt_template = """Usa la siguiente información de contexto para responder preguntas sobre el inventario del supermercado. 
Si no sabes la respuesta basándote en el contexto, di que no tienes esa información en el inventario.

Contexto del inventario:
{context}

Pregunta: {question}

Respuesta detallada y útil:"""
            
            PROMPT = PromptTemplate(
                template=prompt_template,
                input_variables=["context", "question"]
            )
            
            # Crear cadena de QA
            self.qa_chain = RetrievalQA.from_chain_type(
                llm=llm,
                chain_type="stuff",
                retriever=self.vector_store.as_retriever(
                    search_kwargs={"k": 10}
                ),
                return_source_documents=True,
                chain_type_kwargs={"prompt": PROMPT}
            )
            
            print("✅ Agente RAG inicializado correctamente con LangChain")
            
        except Exception as e:
            print(f"️ Error al inicializar RAG: {str(e)}")
            print("Usando modo básico de consultas")
    
    def _df_a_documentos(self) -> list:
        """
        Convierte el DataFrame a una lista de documentos LangChain
        
        Returns:
            list: Lista de objetos Document
        """
        documentos = []
        
        # Crear un documento por cada producto
        for idx, row in self.df.iterrows():
            # Construir texto descriptivo del producto
            texto_producto = f"""
            Producto: {row.get('nombre', f'Producto {idx}')}
            Categoría: {row.get('categoria', 'Sin categoría')}
            Stock Actual: {row.get('stock', 0)} unidades
            Stock Mínimo: {row.get('stock_minimo', 0)} unidades
            Precio: ${row.get('precio', 0):.2f}
            Proveedor: {row.get('proveedor', 'Sin proveedor')}
            """
            
            doc = Document(
                page_content=texto_producto,
                metadata={
                    "nombre": row.get('nombre', f'Producto {idx}'),
                    "categoria": row.get('categoria', 'Sin categoría'),
                    "stock": row.get('stock', 0),
                    "indice": idx
                }
            )
            documentos.append(doc)
        
        # Agregar documento de resumen
        resumen = self._generar_resumen_texto()
        doc_resumen = Document(
            page_content=resumen,
            metadata={"tipo": "resumen_general"}
        )
        documentos.append(doc_resumen)
        
        return documentos
    
    def _generar_resumen_texto(self) -> str:
        """
        Genera un resumen textual del inventario
        
        Returns:
            str: Resumen del inventario
        """
        total_productos = len(self.df)
        total_stock = self.df['stock'].sum() if 'stock' in self.df.columns else 0
        valor_total = (self.df['stock'] * self.df['precio']).sum() if 'stock' in self.df.columns and 'precio' in self.df.columns else 0
        
        resumen = f"""
        RESUMEN GENERAL DEL INVENTARIO
        
        Total de productos: {total_productos}
        Total de unidades en stock: {total_stock}
        Valor total del inventario: ${valor_total:,.2f}
        """
        
        if 'categoria' in self.df.columns:
            resumen += "\n\nDISTRIBUCIÓN POR CATEGORÍA:\n"
            for categoria, cantidad in self.df['categoria'].value_counts().items():
                resumen += f"- {categoria}: {cantidad} productos\n"
        
        if 'stock' in self.df.columns and 'stock_minimo' in self.df.columns:
            productos_criticos = self.df[self.df['stock'] < self.df['stock_minimo']]
            resumen += f"\n\nPRODUCTOS CON STOCK CRÍTICO: {len(productos_criticos)}\n"
            if not productos_criticos.empty:
                for _, row in productos_criticos.head(5).iterrows():
                    resumen += f"- {row['nombre']}: Stock {row['stock']} (mínimo: {row['stock_minimo']})\n"
        
        return resumen
    
    def consultar(self, pregunta: str) -> str:
        """
        Realiza una consulta al agente RAG
        
        Args:
            pregunta: Pregunta del usuario en lenguaje natural
            
        Returns:
            str: Respuesta del agente
        """
        if self.qa_chain is None:
            # Modo básico sin LangChain
            return self._consulta_basica(pregunta)
        
        try:
            # Usar el chain de QA
            resultado = self.qa_chain.invoke({
                "query": pregunta
            })
            
            respuesta = resultado['result']
            
            # Agregar fuentes si están disponibles
            if 'source_documents' in resultado and resultado['source_documents']:
                fuentes = set()
                for doc in resultado['source_documents'][:3]:  # Máximo 3 fuentes
                    if 'nombre' in doc.metadata:
                        fuentes.add(doc.metadata['nombre'])
                
                if fuentes:
                    respuesta += f"\n\n📚 Fuentes consultadas: {', '.join(fuentes)}"
            
            return respuesta
            
        except Exception as e:
            return f"Error al procesar la consulta: {str(e)}. Intentando modo básico..."
    
    def _consulta_basica(self, pregunta: str) -> str:
        """
        Consulta básica sin LangChain (fallback)
        
        Args:
            pregunta: Pregunta del usuario
            
        Returns:
            str: Respuesta basada en análisis directo del DataFrame
        """
        pregunta_lower = pregunta.lower()
        
        # Análisis básico de palabras clave
        if "stock" in pregunta_lower or "unidades" in pregunta_lower:
            return self._analizar_stock(pregunta_lower)
        elif "precio" in pregunta_lower or "caro" in pregunta_lower or "barato" in pregunta_lower:
            return self._analizar_precios(pregunta_lower)
        elif "categor" in pregunta_lower:
            return self._analizar_categorias(pregunta_lower)
        elif "reabastec" in pregunta_lower or "crític" in pregunta_lower or "bajo" in pregunta_lower:
            return self._analizar_stock_critico()
        elif "total" in pregunta_lower or "resumen" in pregunta_lower:
            return self._resumen_general()
        else:
            return self._busqueda_texto_simple(pregunta)
    
    def _analizar_stock(self, pregunta: str) -> str:
        """Analiza consultas sobre stock"""
        if 'stock' not in self.df.columns:
            return "No hay información de stock disponible."
        
        if "menor" in pregunta or "bajo" in pregunta:
            # Extraer número si existe
            import re
            numeros = re.findall(r'\d+', pregunta)
            threshold = int(numeros[0]) if numeros else 10
            
            productos_bajos = self.df[self.df['stock'] < threshold]
            
            if productos_bajos.empty:
                return f"✅ No hay productos con stock menor a {threshold} unidades."
            else:
                respuesta = f"📦 Productos con stock menor a {threshold} unidades:\n\n"
                for _, row in productos_bajos.head(10).iterrows():
                    respuesta += f"- {row['nombre']}: {row['stock']} unidades\n"
                return respuesta
        
        elif "mayor" in pregunta or "alto" in pregunta:
            import re
            numeros = re.findall(r'\d+', pregunta)
            threshold = int(numeros[0]) if numeros else 100
            
            productos_altos = self.df[self.df['stock'] > threshold]
            
            if productos_altos.empty:
                return f"No hay productos con stock mayor a {threshold} unidades."
            else:
                respuesta = f"📦 Productos con stock mayor a {threshold} unidades:\n\n"
                for _, row in productos_altos.head(10).iterrows():
                    respuesta += f"- {row['nombre']}: {row['stock']} unidades\n"
                return respuesta
        
        else:
            # Stock general
            total = self.df['stock'].sum()
            promedio = self.df['stock'].mean()
            return f"📊 Stock Total: {total} unidades\nStock Promedio por producto: {promedio:.0f} unidades"
    
    def _analizar_precios(self, pregunta: str) -> str:
        """Analiza consultas sobre precios"""
        if 'precio' not in self.df.columns:
            return "No hay información de precios disponible."
        
        if "más caro" in pregunta or "mayor precio" in pregunta:
            top_caros = self.df.nlargest(5, 'precio')
            respuesta = " Productos más caros:\n\n"
            for _, row in top_caros.iterrows():
                respuesta += f"- {row['nombre']}: ${row['precio']:.2f}\n"
            return respuesta
        
        elif "más barato" in pregunta or "menor precio" in pregunta:
            top_baratos = self.df.nsmallest(5, 'precio')
            respuesta = " Productos más baratos:\n\n"
            for _, row in top_baratos.iterrows():
                respuesta += f"- {row['nombre']}: ${row['precio']:.2f}\n"
            return respuesta
        
        else:
            promedio = self.df['precio'].mean()
            maximo = self.df['precio'].max()
            minimo = self.df['precio'].min()
            return f"💵 Precio Promedio: ${promedio:.2f}\nPrecio Máximo: ${maximo:.2f}\nPrecio Mínimo: ${minimo:.2f}"
    
    def _analizar_categorias(self, pregunta: str) -> str:
        """Analiza consultas sobre categorías"""
        if 'categoria' not in self.df.columns:
            return "No hay información de categorías disponible."
        
        if "cuántas" in pregunta or "cantidad" in pregunta:
            num_categorias = self.df['categoria'].nunique()
            return f"📂 Hay {num_categorias} categorías diferentes en el inventario."
        
        elif "productos" in pregunta:
            respuesta = "📂 Productos por categoría:\n\n"
            for categoria, cantidad in self.df['categoria'].value_counts().items():
                respuesta += f"- {categoria}: {cantidad} productos\n"
            return respuesta
        
        else:
            return self._analizar_categorias("")
    
    def _analizar_stock_critico(self) -> str:
        """Analiza productos con stock crítico"""
        if 'stock' not in self.df.columns or 'stock_minimo' not in self.df.columns:
            return "No hay información suficiente para analizar stock crítico."
        
        productos_criticos = self.df[self.df['stock'] < self.df['stock_minimo']]
        
        if productos_criticos.empty:
            return "✅ ¡Excelente! No hay productos con stock crítico. Todos los productos están por encima del stock mínimo."
        
        respuesta = f"⚠️ ALERTA: {len(productos_criticos)} productos con stock crítico:\n\n"
        
        # Calcular cantidad a reordenar
        productos_criticos = productos_criticos.copy()
        productos_criticos['a_reordenar'] = productos_criticos['stock_minimo'] * 2 - productos_criticos['stock']
        
        for _, row in productos_criticos.iterrows():
            respuesta += f"🔴 {row['nombre']}\n"
            respuesta += f"   Stock actual: {row['stock']} (mínimo: {row['stock_minimo']})\n"
            respuesta += f"   Se recomienda ordenar: {row['a_reordenar']} unidades\n\n"
        
        return respuesta
    
    def _resumen_general(self) -> str:
        """Proporciona un resumen general del inventario"""
        total_productos = len(self.df)
        total_stock = self.df['stock'].sum() if 'stock' in self.df.columns else 0
        valor_total = (self.df['stock'] * self.df['precio']).sum() if 'stock' in self.df.columns and 'precio' in self.df.columns else 0
        
        respuesta = f"""📊 RESUMEN GENERAL DEL INVENTARIO

📦 Total de productos: {total_productos}
📦 Unidades en stock: {total_stock:,}
 Valor total del inventario: ${valor_total:,.2f}
"""
        
        if 'categoria' in self.df.columns:
            respuesta += f"\n📂 Total de categorías: {self.df['categoria'].nunique()}"
        
        if 'stock' in self.df.columns and 'stock_minimo' in self.df.columns:
            criticos = len(self.df[self.df['stock'] < self.df['stock_minimo']])
            respuesta += f"\n⚠️ Productos con stock crítico: {criticos}"
        
        return respuesta
    
    def _busqueda_texto_simple(self, pregunta: str) -> str:
        """Búsqueda simple de texto en el inventario"""
        # Buscar en nombre de productos
        resultados = self.df[self.df['nombre'].str.contains(pregunta, case=False, na=False)]
        
        if not resultados.empty:
            respuesta = f" Productos encontrados para '{pregunta}':\n\n"
            for _, row in resultados.head(5).iterrows():
                respuesta += f"- {row['nombre']}\n"
                if 'stock' in row:
                    respuesta += f"  Stock: {row['stock']}\n"
                if 'precio' in row:
                    respuesta += f"  Precio: ${row['precio']:.2f}\n"
            return respuesta
        else:
            return f"No se encontraron productos que coincidan con '{pregunta}'. Intenta con otro término o usa el dashboard para explorar el inventario."
    
    def actualizar_inventario(self, nuevo_df: pd.DataFrame):
        """
        Actualiza el inventario y reinicializa el RAG
        
        Args:
            nuevo_df: Nuevo DataFrame con el inventario actualizado
        """
        self.df = nuevo_df
        if LANGCHAIN_AVAILABLE and self.api_key:
            self._inicializar_rag()