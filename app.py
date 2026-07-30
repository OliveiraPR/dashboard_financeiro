import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from acoes import ACOES_B3
from deep_translator import GoogleTranslator

# Configuração da página
st.set_page_config(
    page_title="Dashboard Financeiro & Fundamentalista",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Dashboard de Análise Financeira & Fundamentalista")

# Criando as abas principais
tab_comparativo, tab_fundamentalista = st.tabs([
    "📊 Comparativo de Retornos (%)", 
    "🏢 Raio-X Fundamentalista"
])

# ==============================================================================
# ABA 1: COMPARATIVO DE RETORNOS
# ==============================================================================
with tab_comparativo:
    st.header("Comparador de Retornos Acumulados")
    st.markdown("Compare o rendimento percentual relativo entre duas ou mais ações ao longo do tempo.")

    opcoes_formatadas = [f"{ticker} - {nome}" for ticker, nome in ACOES_B3.items()]

    col_sel1, col_sel2 = st.columns([2, 1])
    
    with col_sel1:
        ativos_selecionados = st.multiselect(
            "Selecione as Ações da Lista:",
            options=opcoes_formatadas,
            default=["PETR4.SA - Petrobras PN", "VALE3.SA - Vale ON", "^BVSP - Índice Bovespa (Ibovespa)"]
        )
    
    with col_sel2:
        periodo_comp = st.selectbox(
            "Período de Análise:",
            options=["1mo", "3mo", "6mo", "1y", "2y", "5y", "ytd"],
            index=3,
            key="periodo_comp"
        )

    ticker_manual = st.text_input(
        "Ou digite outro Ticker manualmente (separados por vírgula):", 
        placeholder="ex: AAPL, MSFT, ITUB4.SA",
        key="ticker_manual_comp"
    )

    tickers_para_buscar = [item.split(" - ")[0] for item in ativos_selecionados]
    if ticker_manual:
        outros_tickers = [t.strip().upper() for t in ticker_manual.split(",") if t.strip()]
        tickers_para_buscar.extend(outros_tickers)
    tickers_para_buscar = list(dict.fromkeys(tickers_para_buscar))

    @st.cache_data
    def carregar_dados_multiplos(tickers, tempo):
        if not tickers:
            return pd.DataFrame()
        df = yf.download(tickers, period=tempo, progress=False)["Close"]
        if isinstance(df, pd.Series):
            df = df.to_frame(name=tickers[0])
        return df

    if tickers_para_buscar:
        dados_comp = carregar_dados_multiplos(tickers_para_buscar, periodo_comp)

        if not dados_comp.empty and not dados_comp.dropna(how="all").empty:
            dados_comp = dados_comp.dropna(how="all")
            dados_norm = ((dados_comp / dados_comp.iloc[0]) - 1) * 100

            st.subheader("Performance no Período Selecionado")
            cols = st.columns(min(len(tickers_para_buscar), 5))
            
            for idx, ticker in enumerate(tickers_para_buscar):
                if ticker in dados_norm.columns:
                    retorno_total = dados_norm[ticker].dropna().iloc[-1]
                    ultimo_preco = dados_comp[ticker].dropna().iloc[-1]
                    
                    with cols[idx % 5]:
                        st.metric(
                            label=ticker,
                            value=f"R$ {ultimo_preco:.2f}" if ".SA" in ticker else f"$ {ultimo_preco:.2f}",
                            delta=f"{retorno_total:+.2f}%"
                        )

            fig_comp = go.Figure()
            for col in dados_norm.columns:
                fig_comp.add_trace(go.Scatter(
                    x=dados_norm.index,
                    y=dados_norm[col],
                    mode='lines',
                    name=col,
                    hovertemplate='%{x|%d/%m/%Y}<br>' + col + ': <b>%{y:+.2f}%</b>'
                ))

            fig_comp.update_layout(
                title="Comparativo de Rentabilidade Relativa (%)",
                yaxis_title="Variação Percentual (%)",
                xaxis_title="Data",
                template="plotly_dark",
                height=500,
                hovermode="x unified",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            fig_comp.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.7)
            st.plotly_chart(fig_comp, use_container_width=True)

            with st.expander("Ver Tabela de Variação Percentual (%)"):
                st.dataframe(dados_norm.sort_index(ascending=False).style.format("{:+.2f}%"))
        else:
            st.error("Não foi possível carregar os dados para os ativos selecionados.")
    else:
        st.info("Selecione ao menos um ativo para visualizar o comparativo.")

# ==============================================================================
# ABA 2: RAIO-X FUNDAMENTALISTA
# ==============================================================================
with tab_fundamentalista:
    st.header("🏢 Análise Fundamentalista de Empresa")
    
    # Seleção de ativo para análise individual
    col_fund1, col_fund2 = st.columns([2, 1])
    with col_fund1:
        ativo_fund = st.selectbox(
            "Selecione uma ação da lista:",
            options=opcoes_formatadas,
            index=0,
            key="select_fund"
        )
        ticker_fund = ativo_fund.split(" - ")[0]
    
    with col_fund2:
        ticker_manual_fund = st.text_input(
            "Ou digite outro Ticker (ex: WEGE3.SA, AAPL):",
            placeholder="WEGE3.SA",
            key="input_fund"
        )
        if ticker_manual_fund.strip():
            ticker_fund = ticker_manual_fund.strip().upper()

    @st.cache_data
    def carregar_dados_fundamentalistas(simbolo):
        acao = yf.Ticker(simbolo)
        info = acao.info
        financials = acao.financials
        return info, financials

    if ticker_fund:
        try:
            with st.spinner(f"Buscando dados fundamentalistas de {ticker_fund}..."):
                info, df_financials = carregar_dados_fundamentalistas(ticker_fund)

            if info and "longName" in info:
                st.subheader(f"📌 {info.get('longName', ticker_fund)} ({ticker_fund})")
                
                # Resumo e Setor
                setor = info.get("sector", "N/A")
                industria = info.get("industry", "N/A")
                pais = info.get("country", "N/A")
                st.caption(f"**Setor:** {setor} | **Indústria:** {industria} | **País:** {pais}")

                st.markdown("---")
                st.markdown("### 📊 Principais Indicadores Valuation e Eficiência")

                # Extração de Métricas com fallback para N/A
                pe = info.get("trailingPE")
                pb = info.get("priceToBook")
                dy = info.get("dividendYield")
                margem_liq = info.get("profitMargins")
                roe = info.get("returnOnEquity")

                # Formatação dos valores
                pe_str = f"{pe:.2f}" if pe else "N/A"
                pb_str = f"{pb:.2f}" if pb else "N/A"
                dy_str = f"{dy * 100:.2f}%" if dy else "N/A"
                margem_liq_str = f"{margem_liq * 100:.2f}%" if margem_liq else "N/A"
                roe_str = f"{roe * 100:.2f}%" if roe else "N/A"

                # Exibição das métricas em colunas
                kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
                kpi1.metric("P/L (Preço / Lucro)", pe_str)
                kpi2.metric("P/VP (Preço / Val. Pat.)", pb_str)
                kpi3.metric("Dividend Yield (DY)", dy_str)
                kpi4.metric("Margem Líquida", margem_liq_str)
                kpi5.metric("ROE (Ret. s/ Patrimônio)", roe_str)

                st.markdown("---")
                st.markdown("### 💰 DRE - Receita Total vs. Lucro Líquido (Histórico Anual)")

                if df_financials is not None and not df_financials.empty:
                    # Linhas chave do DRE no yfinance
                    linhas_receita = ["Total Revenue", "Operating Revenue"]
                    linhas_lucro = ["Net Income", "Net Income Common Stockholders"]

                    receita_row = next((r for r in linhas_receita if r in df_financials.index), None)
                    lucro_row = next((r for r in linhas_lucro if r in df_financials.index), None)

                    if receita_row and lucro_row:
                        df_dre = pd.DataFrame({
                            "Receita Total": df_financials.loc[receita_row],
                            "Lucro Líquido": df_financials.loc[lucro_row]
                        })

                        df_dre.index = pd.to_datetime(df_dre.index).year
                        df_dre = df_dre.sort_index(ascending=True)

                        fig_dre = go.Figure()
                        
                        fig_dre.add_trace(go.Bar(
                            x=df_dre.index,
                            y=df_dre["Receita Total"] / 1e9,
                            name="Receita Total (Bi)",
                            marker_color="#1f77b4"
                        ))
                        
                        fig_dre.add_trace(go.Bar(
                            x=df_dre.index,
                            y=df_dre["Lucro Líquido"] / 1e9,
                            name="Lucro Líquido (Bi)",
                            marker_color="#2ca02c"
                        ))

                        fig_dre.update_layout(
                            barmode="group",
                            title=f"Evolução Financeira Anual - {ticker_fund} (Valores em Bilhões)",
                            xaxis_title="Ano",
                            yaxis_title="Valor (Bilhões)",
                            template="plotly_dark",
                            height=450,
                            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                        )

                        st.plotly_chart(fig_dre, use_container_width=True)
                    else:
                        st.warning("Receita ou Lucro não identificados no DRE deste ativo.")

                    # Tabela detalhada formatada com tratamento de versão do Pandas
                    with st.expander("📄 Ver DRE Completo (Demonstração do Resultado em R$)"):
                        format_func = lambda x: f"{x:,.0f}" if isinstance(x, (int, float)) and not pd.isna(x) else x
                        
                        if hasattr(df_financials, "map"):
                            df_formatado = df_financials.map(format_func)
                        else:
                            df_formatado = df_financials.applymap(format_func)
                            
                        st.dataframe(df_formatado)
                else:
                    st.warning("Dados de demonstrativos financeiros não disponíveis para este ticker.")

                # Resumo sobre a empresa com tradução
                with st.expander("📖 Sobre a Empresa"):
                    resumo_ingles = info.get("longBusinessSummary", "Resumo não disponível.")
                    
                    if resumo_ingles != "Resumo não disponível.":
                        traduzir = st.checkbox("Translate / Traduzir para o Português 🇧🇷", value=True, key=f"trad_{ticker_fund}")
                        
                        if traduzir:
                            try:
                                with st.spinner("Traduzindo resumo para português..."):
                                    resumo_pt = GoogleTranslator(source='auto', target='pt').translate(resumo_ingles)
                                    st.write(resumo_pt)
                            except Exception as e:
                                st.warning("Não foi possível traduzir no momento. Exibindo em inglês:")
                                st.write(resumo_ingles)
                        else:
                            st.write(resumo_ingles)
                    else:
                        st.write(resumo_ingles)

            else:
                st.error("Não foi possível encontrar informações fundamentalistas para este Ticker.")

        except Exception as e:
            st.error(f"Erro ao carregar dados fundamentalistas: {e}")
