case
    when payment_method in ('credit_card', 'bank_transfer') then 'cash'
    when payment_method in ('coupon', 'gift_card') then 'non_cash'
    else 'unknown'
end
