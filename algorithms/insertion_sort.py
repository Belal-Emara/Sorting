"""Insertion Sort: TEMPORARY PLACEHOLDER.

This file is a stand-in so the GUI knows the algorithm exists. It contains no
sorting logic and the GUI treats it as "not available yet".

To integrate the real implementation:
  1. Replace the body of ``insertion_sort`` below with your code (keep the name), or paste
     your existing file over this one.
  2. Delete the ``IMPLEMENTED = False`` line (or set it to True).
  3. Fill in the owner / formula / metric definition in ``core/registry.py``.

Contract: return ``(sorted_copy, stats)`` with ``stats["metric_name"]`` set to
"comparisons" and ``stats["count"]`` an int. Do not modify the input list.
Optional trace: the array after each outer-loop pass (n <= 20).
Put those lines in ``stats["trace"]`` as a list of strings.
"""



def insertion_sort(array):
  array = array.copy()
  comparisons = 0
      
  for i in range(1,len(array)):
          
    key = array[i]
    j = i - 1    # for moving backward 
    
    while j >= 0:
      comparisons += 1
      if key > array[j] :
          break
      array[j+1] = array[j]
      j -= 1
        
    array[j+1] = key
  stats = {
     "metric_name": "comparisons",
     "count" : comparisons
  }
  return array ,  stats
