---
name: stock_quote
track: bonus
kind: lookup
requires_env: []
inputs: [symbol]
outputs: [symbol, price, currency, change_percent]
side_effect: false
---
# stock_quote

Tra cứu thông tin giá cổ phiếu và biến động thị trường của một mã công ty. Trả về thông tin giả lập cho mục đích test lab.
