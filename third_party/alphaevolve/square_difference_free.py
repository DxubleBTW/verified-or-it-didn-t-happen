#@title Verification code

# pylint: disable=unused-import
# pylint: disable=g-bad-import-order



def is_square_free(n):
  """Checks if an integer n is square-free.

  Args:
      n (int): The integer to check.

  Returns:
      bool: True if n is square-free, False otherwise.
  """
  if n <= 1:
    return True  # 1 is considered square-free

  # Handle negative numbers (square-freeness is usually defined for positive
  # integers)
  if n < 0:
    n = -n

  # Check divisibility by squares of primes up to sqrt(n)
  d = 2
  while d * d <= n:
    if n % (d * d) == 0:
      return False
    d += 1
  return True


def get_score(best_list, best_m):
  """Returns the score for the best list."""
  # if best_m is not square-free, return 0
  if not is_square_free(best_m):
    return 0
  best_list_set = set(best_list)
  # reduce each element mod best_m
  best_list_set = {x % best_m for x in best_list_set}
  kth_power_residues = set()
  for y in range(1, best_m):
    residue = pow(y, 2, best_m)
    if residue != 0:
      kth_power_residues.add(residue)
  non_zero_residues = sorted(list(kth_power_residues))

  # Verify that no two elements differ by a non-zero k-th power residue
  for i in best_list_set:
    for j in best_list_set:
      if (i - j) % best_m in non_zero_residues:
        return 0

  return 1 - 1.0 / 2.0 + math.log(len(best_list_set)) / (2 * math.log(best_m))


def format_feedback_repr(feedback):
  """Formats feedback dictionary for representation in code."""
  formatted_feedback = {}
  for key, value in feedback.items():
    if isinstance(value, np.ndarray):
      repr_str = repr(value)  # Get repr string (e.g., "array([[...], [...]])")
      cleaned_repr_str = re.sub(r'[\n\s]+', ' ', repr_str)  # Clean up

      # Remove the leading "array(" and trailing ")" from repr string, then wrap
      # with "np.array(...)"
      array_content = cleaned_repr_str[
          6:-1
      ]  # Extract content inside "array(...)"

      if np.iscomplexobj(value):
        formatted_feedback[key] = (  # Use extracted content in np.array
            f'np.array({array_content}, dtype=np.complex128)'
        )
      elif not np.issubdtype(value.dtype, np.inexact):
        formatted_feedback[key] = f'np.array({array_content}, dtype=np.float64)'
      else:
        formatted_feedback[key] = f'np.array({array_content})'

    elif isinstance(value, list):
      formatted_feedback[key] = repr(value)  # Use standard repr for lists
    else:
      formatted_feedback[key] = repr(value)
  return formatted_feedback


def evaluate(
    hypers: Mapping[str, Any],
) -> tuple[dict[str, float], dict[str, str]]:
  """Evaluates the program and returns the score and feedback."""
  result = {}
  feedback = {}
  del hypers
  best_list, best_m = find_best_set_furstenberg()
  best_list = [x % best_m for x in best_list]
  best_list = sorted(list(set(best_list)))
  score = get_score(best_list, best_m)

  result['score'] = score
  feedback['best_list'] = best_list
  feedback['best_score_found'] = score
  feedback['best_m'] = best_m
  feedback = format_feedback_repr(feedback)
  return result, feedback