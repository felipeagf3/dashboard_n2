

import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

# --- 1. CONFIGURAÇÃO E CARREGAMENTO ---
st.set_page_config(layout="wide") # Layout mais amplo
st.title("📊 Dashboard de Análise de Vendas de Eletrônicos")
st.write("Análise de Receita, Volume e Desempenho de Produtos.")

# Função para carregar dados de forma eficiente (cache)
@st.cache_data
def load_data():
    try:
        
        df = pd.read_csv('electronics_sales.csv.csv') 
        return df
    except FileNotFoundError:
        st.error("Erro: Arquivo 'electronics_sales.csv.csv' não encontrado. Coloque o arquivo na pasta do projeto.")
        return pd.DataFrame() 

df = load_data()

# Se o carregamento falhou, para a execução
if df.empty:
    st.stop()

# --- 2. LIMPEZA E TRANSFORMAÇÃO ---
try:
    # 2.1. Conversão da Coluna de Data (Order Date)
    df['Order Date'] = pd.to_datetime(df['Order Date'], errors='coerce', format='mixed')
    df['Mês'] = df['Order Date'].dt.to_period('M')

    # 2.2. Criação da Coluna 'Cidade' (Necessário para o Filtro)
   
    df['Cidade'] = df['Purchase Address'].apply(lambda x: x.split(',')[1].strip() if pd.notna(x) else 'Desconhecida')

    # 2.3. Criação da Métrica 'Receita'

    df['Receita'] = df['Quantity Ordered'] * df['Price Each']

    # 2.4. Tratamento de Valores Nulos (após a criação das colunas)
    df.dropna(inplace=True)

except KeyError as e:
    st.error(f"Erro de Coluna: Uma coluna necessária está ausente ou com nome errado. Verifique se o nome das colunas está exato: {e}")
    st.stop()


# --- 3. FILTROS (BARRA LATERAL) ---
st.sidebar.header("Filtros")

# Filtro de Cidade (Usando a coluna 'Cidade')
if 'Cidade' in df.columns:
    cidade_selecionada = st.sidebar.multiselect(
        "Selecione a(s) Cidade(s):",
        options=df['Cidade'].unique(),
        default=df['Cidade'].unique()
    )
    df_filtrado = df[df['Cidade'].isin(cidade_selecionada)]
else:
    # Se a criação da coluna Cidade falhou, usa o DataFrame original
    df_filtrado = df


# --- 4. CÁLCULO E EXIBIÇÃO DAS MÉTRICAS ---
if df_filtrado.empty:
    st.warning("Nenhum dado encontrado com os filtros selecionados.")
else:
    # 4.1. Cálculos
    receita_total = df_filtrado['Receita'].sum()
    quantidade_total = df_filtrado['Quantity Ordered'].sum()
    ticket_medio = df_filtrado['Receita'].mean()
    
    produto_mais_vendido = "N/A"
    if 'Product' in df_filtrado.columns:
        produto_mais_vendido = df_filtrado.groupby('Product')['Quantity Ordered'].sum().idxmax()
    
    # 4.2. Exibição
    st.subheader("Métricas de Desempenho")
    col1, col2, col3, col4 = st.columns(4)
    
    # Formatação para o padrão brasileiro (R$ X.XXX,XX)
    def formatar_br(valor, moeda=True):
        prefixo = "R$ " if moeda else ""
        return f"{prefixo}{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    
    with col1:
        st.metric(label="💰 Receita Total", value=formatar_br(receita_total))
        
    with col2:
        st.metric(label="📦 Unidades Vendidas", value=f"{quantidade_total:,.0f}".replace(",", "."))
        
    with col3:
        st.metric(label="💵 Ticket Médio", value=formatar_br(ticket_medio))
        
    with col4:
        st.metric(label="👑 Produto Mais Vendido", value=produto_mais_vendido)

# --- 5. GRÁFICOS INTERATIVOS ---

if not df_filtrado.empty:
    
    # 5.1. Evolução da Receita Mensal (Gráfico de Linha)
    st.subheader("📈 Evolução da Receita Total Mensal")

    df_receita_mensal = df_filtrado.groupby(df_filtrado['Mês'].astype(str))['Receita'].sum().reset_index()
    df_receita_mensal.columns = ['Mês', 'Receita Total']

    fig_receita_mensal = px.line(
        df_receita_mensal,
        x='Mês',
        y='Receita Total',
        title='Tendência de Vendas ao Longo do Tempo',
        markers=True,
        template='plotly_white'
    )
    st.plotly_chart(fig_receita_mensal, use_container_width=True)


    # 5.2. Distribuição da Receita por Produto (Gráfico de Barras)
    st.subheader("📦 Top 10 Produtos por Receita")

    
    if 'Product' in df_filtrado.columns:
        df_receita_produto = df_filtrado.groupby('Product')['Receita'].sum().sort_values(ascending=False).head(10).reset_index()
        
        fig_receita_produto = px.bar(
            df_receita_produto,
            x='Receita', 
            y='Product', 
            orientation='h', 
            title='Contribuição Individual dos 10 Principais Produtos',
            template='plotly_white'
        )
        st.plotly_chart(fig_receita_produto, use_container_width=True)
    else:
        st.warning("Não é possível gerar o gráfico de produtos: Coluna 'Product' ausente.")


    # --- 6. EXIBIÇÃO DE DADOS BRUTOS  ---
    st.subheader("Tabela de Dados (Amostra)")
    # Exibe a tabela de dados brutos filtrados (apenas as primeiras linhas)
    st.dataframe(df_filtrado[['Order Date', 'Product', 'Quantity Ordered', 'Price Each', 'Receita', 'Cidade']].head(100))
