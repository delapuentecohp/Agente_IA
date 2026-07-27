# Agente Inteligente de Gestión de Inventario

## Descripción
Sistema inteligente de gestión de inventario para supermercados que utiliza **RAG (Retrieval-Augmented Generation)** con LangChain y una interfaz interactiva en **Streamlit**. El agente permite consultar el inventario, generar reportes automáticos de reabastecimiento, visualizar datos mediante gráficos y responder preguntas sobre el stock de productos usando IA.

## Características Principales

- 🤖 **Agente RAG Inteligente**: Consulta el inventario usando lenguaje natural
- 📊 **Visualización de Datos**: Gráficos interactivos de stock, precios y tendencias
- 📈 **Reportes Automáticos**: Generación de Excel con análisis de reabastecimiento
- 🎯 **Detección de Stock Crítico**: Alertas de productos con bajo inventario
- 💬 **Interfaz Conversacional**: Chatbot integrado para consultas del inventario

## Arquitectura del Sistema

### Componentes Principales

1. **main_app.py**: Aplicación principal en Streamlit
2. **ragTest.py**: Lógica del agente RAG con LangChain
3. **graficos.py**: Módulo de visualización y generación de gráficos
4. **reportes.py**: Generación de reportes en Excel
5. **inventario.csv**: Dataset del inventario del supermercado

### Flujo de Datos
