# Order logs

Real API requests, responses, and errors are written to `logs/trading_bot.log`.

`dry_run_examples.log` demonstrates the log format for MARKET, LIMIT, and
STOP_LIMIT requests without claiming that the orders were sent or executed.

Before submission, place at least one MARKET order and one LIMIT order on Binance
Futures Testnet, then include the resulting log file. API keys and signatures are
never written to the log.
