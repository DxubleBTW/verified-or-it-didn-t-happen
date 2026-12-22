#@title Data and verification

import numpy as np

# --- Leech-like Combination ---
def combine_A_B(A_set, B_set, m_modulus_for_B):
  """Combines A and B using L = {a*m + b} and finds empirical_n.

  m_modulus_for_B is the 'm' used when constructing B.
  """
  print(f"\nCombining A={A_set} and B={B_set} with m(N)={m_modulus_for_B}")
  L_set = set()
  for a_val in A_set:
    for b_val in B_set:
      L_set.add(a_val * m_modulus_for_B + b_val)

  if not L_set:
    return []
  sorted_L = sorted(list(L_set))
  return sorted_L


def get_score(combined_set):
  mylist = list(combined_set)

  temp_B_start_list = []
  for x in mylist:  # Ensure all elements are valid integers
    if isinstance(x, (int, float, np.integer, np.floating)) and not np.isnan(x):
      temp_B_start_list.append(int(x))
    else:
      return -float('inf'), False  # Invalid element in list

  B_start = sorted(list(set(temp_B_start_list)))
  if (
      0 not in B_start
  ):  # Ensure 0 is in B_start for the greedy completion strategy
    B_start.append(0)

  differences = set()
  # print(len(B_start))
  if len(B_start) > 2000:
    return -float('inf')
  for i in range(len(B_start)):
    for j in range(i + 1, len(B_start)):
      diff = B_start[j] - B_start[i]
      differences.add(diff)

  max_achieved_diff = 0
  if differences:
    max_achieved_diff = max(differences)

  for v_val in range(1, max_achieved_diff + 2):
    if v_val not in differences:
      if v_val == 1:
        return -100
      # print(v_val,[int(x) for x in combined_set], combined_set, differences)
      return len(B_start) ** 2 / (v_val - 1)


A=[0, 1, 4, 6]
B=[0, 1, 70, 83, 255, 297, 384, 391, 550, 555, 647, 656, 710, 996, 1020, 1232, 1257, 1272, 1452, 1456, 1536, 1614, 1745, 1765, 1948, 2047, 2150, 2188, 2214, 2395, 2407, 2585, 2612, 2628, 2739, 2758, 2858, 2902, 2974, 3006, 3027, 3245, 3392, 3477, 3526, 3615, 3675, 3727, 3849, 3906, 3935, 4043, 4049, 4253, 4410, 4445, 4578, 4580, 4821, 4855, 4911, 4934, 4973, 5032, 5099, 5149, 5160, 5411, 5452, 5518, 5526, 5658, 5833, 5855, 5926, 5943, 5957, 5994, 6139, 6185, 6281, 6592, 6622, 6669, 6687, 6697, 6742, 6745, 6778, 6967]
L = combine_A_B(A, B, 89**2 + 89 + 1)
get_score(L)
