package JavaQuestions;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

/**
 * Concurrent Collection demo: CopyOnWriteArrayList
 *
 * Why not ArrayList?
 * - ArrayList iterator is fail-fast → ConcurrentModificationException
 *   if another thread structurally modifies during iteration.
 *
 * Why CopyOnWriteArrayList?
 * - Thread-safe
 * - Iterator uses a snapshot (fail-safe) → no CME
 * - Reads are fast; writes are costly (copies the whole array on each write)
 * - Better than Collections.synchronizedList when reads >> writes
 *
 * Related: ConcurrentHashMap, ConcurrentLinkedQueue, CopyOnWriteArraySet
 */
public class ConcurrentCollection {

    public static void main(String[] args) throws InterruptedException {
        // List<String> list = new ArrayList<>(); // ❌ CME risk with concurrent modify+iterate
        List<String> list = new CopyOnWriteArrayList<>();

        list.add("Hello");
        list.add("World");
        list.add("Java");
        list.add("physics");
        list.add("universe");

        // Reader thread — iterates snapshot; may miss items added after snapshot starts
        Runnable reader = () -> {
            for (String s : list) {
                System.out.println(Thread.currentThread().getName() + " : " + s);
                try {
                    Thread.sleep(200);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    return;
                }
            }
        };

        // Writer thread — adds while reader may be iterating (safe, no CME)
        Runnable writer = () -> {
            list.add("Pool");
            list.add("Jokin");
            System.out.println(Thread.currentThread().getName() + " added 'Pool' and 'Jokin'");
        };

        Thread t1 = new Thread(reader, "Reader");
        Thread t2 = new Thread(writer, "Writer");

        t2.start();
        t1.start();

        t2.join();
        t1.join();

        System.out.println("Final list: " + list);
        System.out.println("Both threads finished. Main continues.");
    }
}
