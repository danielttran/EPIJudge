package epi;

import epi.test_framework.EpiTest;
import epi.test_framework.GenericTest;
import epi.test_framework.TestFailure;
import epi.test_framework.TimedExecutor;

import java.util.Iterator;
import java.util.List;

public class SortedListToBst {

  private static DoublyListNode<Integer> head;

  // Returns the root of the corresponding BST. The prev and next fields of the
  // list nodes are used as the BST nodes left and right fields, respectively.
  // The length of the list is given.
  public static DoublyListNode<Integer>
  buildBSTFromSortedList(DoublyListNode<Integer> l, int length) {

    head = l;
    return buildSortedListHelper(0, length);
  }

  // Builds a BST from the (start + 1)-th to the end-th node, inclusive, in l,
  // and returns the root.
  private static DoublyListNode<Integer> buildSortedListHelper(int start,
                                                               int end) {
    if (start >= end) {
      return null;
    }

    int mid = start + ((end - start) / 2);
    DoublyListNode<Integer> left = buildSortedListHelper(start, mid);
    // Previous function call sets head to the successor of the maximum node in
    // the tree rooted at left.
    DoublyListNode<Integer> curr = head;
    head.prev = left;
    head = head.next;
    curr.next = buildSortedListHelper(mid + 1, end);
    return curr;
  }

  public static void compareVectorAndTree(DoublyListNode<Integer> tree,
                                          Iterator<Integer> it)
      throws TestFailure {
    if (tree == null) {
      return;
    }

    compareVectorAndTree(tree.prev, it);

    if (!it.hasNext()) {
      throw new TestFailure("Too few values in the tree");
    }
    if (!it.next().equals(tree.data)) {
      throw new TestFailure("Unexpected value");
    }

    compareVectorAndTree(tree.next, it);
  }

  @EpiTest(testDataFile = "sorted_list_to_bst.tsv")
  public static void buildBSTFromSortedListWrapper(TimedExecutor executor,
                                                   List<Integer> l)
      throws Exception {
    DoublyListNode<Integer> inputList = null;
    for (int i = l.size() - 1; i >= 0; i--) {
      inputList = new DoublyListNode<>(l.get(i), null, inputList);

      if (inputList.next != null) {
        inputList.next.prev = inputList;
      }
    }
    var originals = new java.util.IdentityHashMap<DoublyListNode<Integer>, Integer>();
    for (var n = inputList; n != null; n = n.next) originals.put(n, n.data);
    final DoublyListNode<Integer> finalList = inputList;
    inputList = executor.run(() -> buildBSTFromSortedList(finalList, l.size()));

    class CheckTree {
      int height(DoublyListNode<Integer> node, int depth) throws TestFailure {
        if (node == null) return 0;
        Integer value = originals.remove(node);
        if (depth >= 64 || value == null || !value.equals(node.data))
          throw new TestFailure("Reuse each original node with its original value");
        int left = height(node.prev, depth + 1), right = height(node.next, depth + 1);
        if (Math.abs(left - right) > 1) throw new TestFailure("Balance each subtree");
        return 1 + Math.max(left, right);
      }
    }
    new CheckTree().height(inputList, 0);
    if (!originals.isEmpty()) throw new TestFailure("Missing original nodes");
    Iterator<Integer> current = l.iterator();
    compareVectorAndTree(inputList, current);
    if (current.hasNext()) {
      throw new TestFailure("Too many l in the tree");
    }
  }

  public static void main(String[] args) {
    System.exit(
        GenericTest
            .runFromAnnotations(args, "SortedListToBst.java",
                                new Object() {}.getClass().getEnclosingClass())
            .ordinal());
  }
}
