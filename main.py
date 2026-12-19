class PrimeRange:

    def __init__(self, limit: int) -> None:
        if limit < 2:
            raise ValueError("limit должен быть не меньше 2")
        self.limit = limit

    def __iter__(self):
        for num in range(2, self.limit + 1):
            is_prime = True
            for divisor in range(2, int(num**0.5) + 1):
                if num % divisor == 0:
                    is_prime = False
                    break
            if is_prime:
                yield num


if __name__ == "__main__":
    primes = PrimeRange(30)
    print("Первый проход:", list(primes))
    print("Второй проход:", list(primes))