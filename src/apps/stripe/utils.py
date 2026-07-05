

class OneTimeFee:
    def __init__(self):
        self._fee = 350

    def get_fee(self):
        return self._fee

    def get_fee_for_stripe(self):
        return self._fee * 100