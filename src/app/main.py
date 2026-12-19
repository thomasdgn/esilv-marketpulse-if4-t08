from dash import Dash, html

app = Dash(__name__)

app.layout = html.Main(
    [
        html.H1("MarketPulse"),
        html.P("NVIDIA and Microsoft compared with the S&P 500"),
    ]
)

if __name__ == "__main__":
    app.run()
