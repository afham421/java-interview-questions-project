package JavaQuestions.Threading_Concurrency;

/**
 * Common Thread operations (demo)
 *
 * Related:
 *   `thread priority`, `DaemonThread.java`, `Threads_LifeCycle`
 *   `start() and run()`, `wait() vs sleep()`, `Stop() deprecated...`
 *
 * Useful APIs shown:
 *   currentThread(), getName/setName, getState(), isAlive()
 *   sleep(), join(), interrupt()/isInterrupted()
 *   setPriority()/getPriority(), setDaemon()/isDaemon()
 *   threadId() (Java 19+)  // getId() is deprecated
 */
public class ThreadOperations {

    public static void main(String[] args) throws InterruptedException {
        System.out.println("program start");

        // 1) current thread (here: main)
        Thread main = Thread.currentThread();
        System.out.println("current name = " + main.getName());
        main.setName("main-renamed");
        System.out.println("renamed     = " + main.getName());
        System.out.println("id          = " + main.threadId()); // prefer over deprecated getId()
        System.out.println("priority    = " + main.getPriority()); // default often 5
        System.out.println("isDaemon    = " + main.isDaemon());   // main is user thread
        System.out.println("state       = " + main.getState());   // RUNNABLE

        // 2) create a worker and inspect lifecycle-related ops
        Thread worker = new Thread(() -> {
            Thread self = Thread.currentThread();
            System.out.println("worker running: " + self.getName()
                    + " | state=" + self.getState()
                    + " | priority=" + self.getPriority());

            try {
                // sleep is static — prefer Thread.sleep(...)
                // pauses current thread; does NOT release locks it already holds
                Thread.sleep(1000);
            } catch (InterruptedException e) {
                // restore interrupt flag, then exit
                Thread.currentThread().interrupt();
                System.out.println("worker interrupted during sleep");
                return;
            }

            System.out.println("worker finished work");
        }, "worker-1");

        worker.setPriority(Thread.NORM_PRIORITY); // 1..10 (MIN=1, NORM=5, MAX=10)
        worker.setDaemon(false); // user thread (keeps JVM alive until done)

        System.out.println("before start: alive=" + worker.isAlive()
                + " state=" + worker.getState()); // NEW

        worker.start(); // NEW → RUNNABLE
        System.out.println("after start : alive=" + worker.isAlive()
                + " state=" + worker.getState()); // RUNNABLE (or TIMED_WAITING soon)

        // Optional: ask worker to stop cooperatively
        // worker.interrupt();

        // 3) join — current thread waits until worker terminates
        worker.join();
        System.out.println("after join  : alive=" + worker.isAlive()
                + " state=" + worker.getState()); // TERMINATED

        // 4) sleep on main (demo delay)
        Thread.sleep(500);

        System.out.println("program end");
    }
}

/*
 * Interview quick notes:
 *
 * currentThread()  → Thread object of caller
 * setName/getName  → identify threads in logs
 * start()          → create/schedule new thread (not run())
 * sleep(ms)        → TIMED_WAITING; static method; keeps held locks
 * join()           → wait for another thread to finish
 * interrupt()      → cooperative cancel signal (not Thread.stop())
 * isAlive()        → started and not yet terminated
 * getState()       → NEW/RUNNABLE/BLOCKED/WAITING/TIMED_WAITING/TERMINATED
 * setPriority      → hint only (1..10), not a guarantee
 * setDaemon(true)  → must be BEFORE start(); daemon won't keep JVM alive
 * threadId()       → modern id API (getId() deprecated since Java 19)
 */
