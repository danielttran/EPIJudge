#include <iterator>
#include <unordered_map>
#include <memory>
#include <vector>

#include "doubly_list_node.h"
#include "test_framework/generic_test.h"
#include "test_framework/test_failure.h"
#include "test_framework/timed_executor.h"

using std::make_shared;
using std::vector;

shared_ptr<ListNode<int>> BuildBSTFromSortedDoublyListHelper(
    shared_ptr<ListNode<int>>*, int, int);

// Returns the root of the corresponding BST. The prev and next fields of the
// list nodes are used as the BST nodes left and right fields, respectively.
// The length of the list is given.
shared_ptr<ListNode<int>> BuildBSTFromSortedDoublyList(
    shared_ptr<ListNode<int>> l, int length) {
  return BuildBSTFromSortedDoublyListHelper(&l, 0, length);
}

// Builds a BST from the (start + 1)-th to the end-th node, inclusive, in l,
// and returns the root.
shared_ptr<ListNode<int>> BuildBSTFromSortedDoublyListHelper(
    shared_ptr<ListNode<int>>* l_ptr, int start, int end) {
  if (start >= end) {
    return nullptr;
  }

  int mid = start + ((end - start) / 2);
  auto left = BuildBSTFromSortedDoublyListHelper(l_ptr, start, mid);
  // The last function call sets l_ptr to the successor of the maximum node in
  // the tree rooted at left.
  auto curr = *l_ptr;
  *l_ptr = (*l_ptr)->next;
  curr->prev = left;
  curr->next = BuildBSTFromSortedDoublyListHelper(l_ptr, mid + 1, end);
  return curr;
}

void CompareVectorAndTree(const shared_ptr<ListNode<int>>& tree,
                          vector<int>::const_iterator& current,
                          const vector<int>::const_iterator& end) {
  if (!tree) {
    return;
  }

  CompareVectorAndTree(tree->prev, current, end);

  if (current == end) {
    throw TestFailure("Too few values in the tree");
  }
  if (*current != tree->data) {
    throw TestFailure("Unexpected value");
  }
  ++current;

  CompareVectorAndTree(tree->next, current, end);
}

void BuildBSTFromSortedDoublyListWrapper(TimedExecutor& executor,
                                         const vector<int>& l) {
  shared_ptr<ListNode<int>> input_list;
  for (auto it = rbegin(l); it != rend(l); ++it) {
    input_list = make_shared<ListNode<int>>(*it, nullptr, input_list);
    if (input_list->next) {
      input_list->next->prev = input_list;
    }
  }

  std::unordered_map<shared_ptr<ListNode<int>>, int> originals;
  for (auto node = input_list; node; node = node->next)
    originals.emplace(node, node->data);

  input_list = executor.Run([&] {
    return BuildBSTFromSortedDoublyList(input_list, static_cast<int>(l.size()));
  });

  auto validate = [&](auto&& self, const shared_ptr<ListNode<int>>& node, int depth) -> int {
    if (!node) return 0;
    auto saved = originals.find(node);
    if (depth >= 64 || saved == originals.end() || saved->second != node->data)
      throw TestFailure("Reuse each original node with its original value");
    originals.erase(saved);
    int left = self(self, node->prev, depth + 1);
    int right = self(self, node->next, depth + 1);
    if (left > right + 1 || right > left + 1) throw TestFailure("Balance each subtree");
    return 1 + (left > right ? left : right);
  };
  validate(validate, input_list, 0);
  if (!originals.empty()) throw TestFailure("Missing original nodes");
  auto current = begin(l);
  CompareVectorAndTree(input_list, current, end(l));
  if (current != end(l)) {
    throw TestFailure("Too many values in the tree");
  }

  while (input_list) {
    input_list->prev.reset();
    input_list = input_list->next;
  }
}

// clang-format off


int main(int argc, char* argv[]) {
  std::vector<std::string> args {argv + 1, argv + argc};
  std::vector<std::string> param_names {"executor", "l"};
  return GenericTestMain(args, "sorted_list_to_bst.cc", "sorted_list_to_bst.tsv", &BuildBSTFromSortedDoublyListWrapper,
                         DefaultComparator{}, param_names);
}
// clang-format on
