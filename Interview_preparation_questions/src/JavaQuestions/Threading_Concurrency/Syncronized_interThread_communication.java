package JavaQuestions.Threading_Concurrency;

/**
 * Synchronized + inter-thread communication demo (Producer-Consumer)
 *
 * Related: `Synchronized`, `wait() vs sleep()`
 *
 * Concepts:
 * - synchronized → only one thread in critical section on this object
 * - wait()       → release lock and wait until notify/notifyAll
 * - notify()     → wake one waiting thread on same monitor
 * - notifyAll()  → wake all waiting threads on same monitor
 *
 * Interview-critical rule:
 *   ALWAYS wait in a while(condition), NOT if(condition)
 *   (spurious wakeups / condition may still be false after wake)
 *
 * Why not only sleep()?
 *   Different producer/consumer speeds cause missed values or races.
 *   wait/notify coordinates on a shared condition (chance/ready flag).
 *
 * Note: filename/class keep historical spelling "Syncronized".
 */
public class Syncronized_interThread_communication {

    private int n;

    // false → producer turn (slot empty)
    // true  → consumer turn (slot full)
    private boolean chance = false;

    public synchronized void produceThread(int value) {
        while (chance) { // wait while slot is still full
            try {
                wait(); // releases this monitor; waits for notify
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return;
            }
        }

        this.n = value;
        System.out.println("produced : " + this.n);

        chance = true;  // now consumer's turn
        notify();       // wake a waiting consumer (same lock object)
    }

    public synchronized int consumeThread() {
        while (!chance) { // wait while slot is empty
            try {
                wait();
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return -1;
            }
        }

        System.out.println("consumed : " + this.n);
        int value = this.n;

        chance = false; // now producer's turn
        notify();       // wake a waiting producer
        return value;
    }

    public static void main(String[] args) {
        Syncronized_interThread_communication shared =
                new Syncronized_interThread_communication();

        Producer producer = new Producer(shared);
        Consumer consumer = new Consumer(shared);

        producer.start();
        consumer.start();

        // Demo runs until you stop the process.
        // Coordination comes from wait/notify, not from equal sleep times.
    }
}

class Producer extends Thread {
    private final Syncronized_interThread_communication sharedResource;

    Producer(Syncronized_interThread_communication sharedResource) {
        this.sharedResource = sharedResource;
    }

    @Override
    public void run() {
        int i = 0;
        while (!Thread.currentThread().isInterrupted()) {
            sharedResource.produceThread(i++);
            try {
                // Sleep only simulates work. Even if times differ (1s vs 2s),
                // wait/notify still prevents missed/overwritten values.
                Thread.sleep(1000);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                break;
            }
        }
    }
}

class Consumer extends Thread {
    private final Syncronized_interThread_communication sharedResource;

    Consumer(Syncronized_interThread_communication sharedResource) {
        this.sharedResource = sharedResource;
    }

    @Override
    public void run() {
        while (!Thread.currentThread().isInterrupted()) {
            sharedResource.consumeThread();
            try {
                Thread.sleep(2000); // slower consumer — still safe with wait/notify
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                break;
            }
        }
    }
}
