#@title Evaluation code


def saraf_sudan_construction_hidden(p: int, d: int):
  """Implements the Saraf & Sudan / Dvir construction for Kakeya sets for odd p,

  based on the proof from their paper.
  """
  if p % 2 == 0:
    # Fallback for even p, though the problem targets odd primes.
    return np.array([], dtype=np.int64).reshape(0, d)

  squares = {pow(i, 2, p) for i in range(p)}
  final_set = set()

  # Part 1: Construct D_d = { (a_1, ..., a_{d-1}, b) | a_i + b^2 is a square }
  # To do this, we iterate through all `beta` and all tuples of squares `s_i`,
  # then set alpha_i = s_i - beta^2.
  square_tuples = list(product(squares, repeat=d - 1))
  for beta in range(p):
    beta_sq = (beta * beta) % p
    for s_tuple in square_tuples:
      point = []
      for i in range(d - 1):
        alpha_i = (s_tuple[i] - beta_sq + p) % p
        point.append(alpha_i)
      point.append(beta)
      final_set.add(tuple(point))

  # Part 2: Add the hyperplane F^{d-1} x {0}
  for point_coords in product(range(p), repeat=d - 1):
    final_set.add(tuple(list(point_coords) + [0]))

  return np.array(list(final_set), dtype=np.int64)


@njit
def _is_point_in_construction(
    point_to_check: np.ndarray, construction: np.ndarray
) -> bool:
  """Numba-friendly check if a point exists in the construction array."""
  for i in range(construction.shape[0]):
    is_equal = True
    for j in range(construction.shape[1]):
      if construction[i, j] != point_to_check[j]:
        is_equal = False
        break
    if is_equal:
      return True
  return False


@njit
def is_valid_kakeya_numba(construction: np.ndarray, p: int, d: int) -> bool:
  """Checks if a construction is a valid Kakeya set.

  This function is designed to be JIT-compiled with Numba.
  """
  # Manually iterate through all directions, as itertools.product is not available in Numba.
  if d == 3:
    v1 = 0
    for v2 in range(2):
      for v3 in range(p):
        if v1 == 0 and v2 == 0 and v3 == 0:
          continue
        v = np.array([v1, v2, v3], dtype=np.int64)

        found_line_for_v = False
        for i in range(construction.shape[0]):
          x = construction[i]
          line_is_contained = True
          for t in range(1, p):
            point_on_line = (x + t * v) % p
            if not _is_point_in_construction(point_on_line, construction):
              line_is_contained = False
              break
          if line_is_contained:
            found_line_for_v = True
            break
        if not found_line_for_v:
          return False
    v1 = 1
    for v2 in range(p):
      for v3 in range(p):
        if v1 == 0 and v2 == 0 and v3 == 0:
          continue
        v = np.array([v1, v2, v3], dtype=np.int64)

        found_line_for_v = False
        for i in range(construction.shape[0]):
          x = construction[i]
          line_is_contained = True
          for t in range(1, p):
            point_on_line = (x + t * v) % p
            if not _is_point_in_construction(point_on_line, construction):
              line_is_contained = False
              break
          if line_is_contained:
            found_line_for_v = True
            break
        if not found_line_for_v:
          return False
  elif d == 4:
    for v1 in range(2):
      for v2 in range(p):
        for v3 in range(p):
          for v4 in range(p):
            if v1 == 0 and v2 == 0 and v3 == 0 and v4 == 0:
              continue
            v = np.array([v1, v2, v3, v4], dtype=np.int64)

            found_line_for_v = False
            for i in range(construction.shape[0]):
              x = construction[i]
              line_is_contained = True
              for t in range(1, p):
                point_on_line = (x + t * v) % p
                if not _is_point_in_construction(point_on_line, construction):
                  line_is_contained = False
                  break
              if line_is_contained:
                found_line_for_v = True
                break
            if not found_line_for_v:
              return False
  return True


def calculate_score(construction: np.ndarray, p: int, d: int) -> float:
  """Calculates the score for a given construction.

  A higher score is better.
  """
  if (
      not isinstance(construction, np.ndarray)
      or construction.ndim != 2
      or construction.shape[1] != d
  ):
    return np.inf

  if construction.shape[0] == 0:
    return np.inf

  # Remove duplicate points before scoring
  unique_tuples = {tuple(row) for row in construction}
  unique_construction = np.array(list(unique_tuples), dtype=np.int64)
  size = unique_construction.shape[0]

  is_kakeya = is_valid_kakeya_numba(unique_construction, p, d)

  if not is_kakeya:
    return np.inf  # Heavily penalize invalid sets

  return -float(size)


def evaluate() -> tuple[dict[str, float], dict[str, str]]:
  """Evaluates a Kakeya set construction for given parameters."""
  result = {}
  primes_to_test = [
      3,
      5,
      7,
      11,
      13,
      19,
      23,
      29,
      31,
      37,
      41,
      43,
      47,
      53,
  ]
  dims_to_test = [3]

  scores = []
  best_constructions = {}
  time_start = time.time()
  for d in dims_to_test:
    for p in primes_to_test:
      construction = search_for_best_construction(p, d)
      saraf_sudan = saraf_sudan_construction_hidden(p, d)
      score = calculate_score(construction, p, d) + np.random.uniform(0, 0.001)

      if score != np.inf:
        neg_size = score
        normalized_score = neg_size / len(saraf_sudan)
        scores.append(normalized_score)
        print(
            f'p={p}, d={d}: |K|={-neg_size},'
            f' normalized_score={normalized_score:.4f}'
        )
      else:
        print(f'p={p}, d={d}: Invalid construction found.')
        scores.append(-1000)  # Penalize failure

  average_score = np.mean(scores) if scores else 1000
  logging.info('Time taken for full evaluation: %s', time.time() - time_start)
  logging.info('Average score: %s', average_score)
  result['score'] = average_score

  return result