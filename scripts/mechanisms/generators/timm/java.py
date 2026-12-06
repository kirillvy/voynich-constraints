"""Эмуляция java.util: строковый хеш, HashMap, Random (48-битный LCG)."""


def _java_hash(text):
    """java.lang.String.hashCode: h = 31*h + c (32-битное переполнение)."""
    value = 0
    for char in text:
        value = (31 * value + ord(char)) & 0xFFFFFFFF
    return value


class JavaMap:
    """Словарь с порядком обхода java.util.HashMap (по корзинам).

    Генератор выбирает источник случайным индексом из `validGroupDictionary`,
    поэтому порядок обхода обязан совпадать с джаром: иначе индексы указывают
    на другие слова. Java 8 обходит корзины 0..capacity-1, внутри корзины —
    в порядке вставки; ёмкость удваивается при size > 0.75*capacity.
    """

    __slots__ = ("_buckets", "_capacity", "_data", "_threshold")

    def __init__(self):
        self._data = {}
        self._buckets = []
        self._capacity = 0
        self._threshold = 0

    def clear(self):
        """java.util.HashMap.clear (Java 8): таблица сохраняется, корзины пустеют."""
        self._data.clear()
        for bucket in self._buckets:
            bucket.clear()

    def __len__(self):
        return len(self._data)

    def __contains__(self, key):
        return key in self._data

    def get(self, key, default=None):
        return self._data.get(key, default)

    def __iter__(self):
        for bucket in self._buckets:
            for key in bucket:
                yield key

    def items(self):
        for key in self:
            yield key, self._data[key]

    def put(self, key, value=None):
        if key in self._data:
            self._data[key] = value
            return
        if not self._buckets:
            self._capacity = 16
            self._threshold = 12
            self._buckets = [[] for _ in range(16)]
        index = (_java_hash(key.glyph_group)
                 ^ (_java_hash(key.glyph_group) >> 16)) & (self._capacity - 1)
        self._buckets[index].append(key)
        self._data[key] = value
        if len(self._data) > self._threshold:
            self._resize()

    def _resize(self):
        capacity = self._capacity * 2
        buckets = [[] for _ in range(capacity)]
        for index, bucket in enumerate(self._buckets):
            for key in bucket:
                h = _java_hash(key.glyph_group) ^ (_java_hash(key.glyph_group) >> 16)
                buckets[h & (capacity - 1)].append(key)
        self._buckets = buckets
        self._capacity = capacity
        self._threshold = int(capacity * 0.75)

    def add(self, key, amount=1):
        """Инкремент значения; вставка в порядке HashMap."""
        if key in self._data:
            self._data[key] += amount
        else:
            self.put(key, amount)


class JavaRandom:
    """java.util.Random: 48-битный LCG, чтобы прогон был детерминирован.

    Повторяет не только последовательность чисел, но и `nextInt(bound)`
    вместе с отбраковкой, поэтому распределение совпадает с джаром.
    """

    MASK = (1 << 48) - 1
    MULTIPLIER = 0x5DEECE66D
    ADDEND = 0xB

    def __init__(self, seed):
        self._seed = (seed ^ self.MULTIPLIER) & self.MASK

    def _next(self, bits):
        self._seed = (self._seed * self.MULTIPLIER + self.ADDEND) & self.MASK
        return self._seed >> (48 - bits)

    def rand(self, max_value):
        """Аналог nextInt(max_value); rand(0) = 0."""
        if max_value == 0:
            return 0
        if max_value & -max_value == max_value:  # степень двойки
            return (max_value * self._next(31)) >> 31
        bits = self._next(31)
        value = bits % max_value
        while bits - value + (max_value - 1) < 0:
            bits = self._next(31)
            value = bits % max_value
        return value
