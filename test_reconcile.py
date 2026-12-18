"""Unit tests for reconcile.py. Run with: python3 -m unittest"""

import time
import unittest

from reconcile import find_unsettled, merchant_fee_cents


def line(payment_id, amount_cents):
    return {"payment_id": payment_id, "amount_cents": amount_cents}


class FindUnsettledTest(unittest.TestCase):
    def test_same_id_and_amount_is_settled(self):
        self.assertEqual(find_unsettled([line("p1", 1000)], [line("p1", 1000)]), [])

    def test_same_id_with_different_amount_is_unsettled(self):
        self.assertEqual(find_unsettled([line("p1", 2500)], [line("p1", 2400)]), ["p1"])

    def test_same_amount_with_different_id_is_unsettled(self):
        self.assertEqual(find_unsettled([line("p1", 1000)], [line("p2", 1000)]), ["p1"])

    def test_any_matching_line_settles_the_payment(self):
        for amounts in ([2400, 2500], [2500, 2400]):
            with self.subTest(amounts=amounts):
                settlements = [line("p1", amount) for amount in amounts]
                self.assertEqual(find_unsettled([line("p1", 2500)], settlements), [])

    def test_keeps_the_order_of_payments(self):
        payments = [line("p3", 300), line("p1", 100), line("p2", 200)]
        self.assertEqual(find_unsettled(payments, [line("p1", 100)]), ["p3", "p2"])

    def test_empty_inputs(self):
        self.assertEqual(find_unsettled([], [line("p1", 100)]), [])
        self.assertEqual(find_unsettled([line("p1", 100)], []), ["p1"])

    def test_real_night_volume_is_fast(self):
        payments = [line(f"p{i}", 100 + i) for i in range(50_000)]
        settlements = payments[:0:-1]  # reversed, without the first payment

        start = time.perf_counter()
        result = find_unsettled(payments, settlements)
        elapsed = time.perf_counter() - start

        self.assertEqual(result, ["p0"])
        self.assertLess(elapsed, 5)


class MerchantFeeCentsTest(unittest.TestCase):
    def assert_fees(self, cases):
        for amount_cents, rate_percent, expected in cases:
            with self.subTest(amount_cents=amount_cents, rate_percent=rate_percent):
                fee = merchant_fee_cents(amount_cents, rate_percent)
                self.assertEqual(fee, expected)
                self.assertIsInstance(fee, int)

    def test_half_a_cent_goes_up(self):
        # Exact fees: 0.5, 1.5, 2.5, 20.5
        self.assert_fees([(50, "1", 1), (150, "1", 2), (250, "1", 3), (1025, "2", 21)])

    def test_half_a_cent_goes_up_with_decimal_rates(self):
        # Exact fees: 34.5 and 38.5, which float stores as slightly less
        self.assert_fees([(3000, "1.15", 35), (5500, "0.7", 39)])

    def test_other_fractions_go_to_the_nearest_cent(self):
        # Exact fees: 2.49, 2.51, 29.145
        self.assert_fees([(249, "1", 2), (251, "1", 3), (1005, "2.9", 29)])

    def test_whole_and_zero_fees(self):
        self.assert_fees([(1000, "2.9", 29), (0, "2.9", 0), (1000, "0", 0)])


if __name__ == "__main__":
    unittest.main()
