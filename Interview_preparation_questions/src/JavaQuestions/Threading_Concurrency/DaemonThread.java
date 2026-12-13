package JavaQuestions.Threading_Concurrency;

/**
 * Daemon Thread — interview notes + demo
 *
 * Related: user (non-daemon) threads, JVM shutdown, Thread lifecycle
 *
 * ────────────────────────────────────────
 * What is a Daemon thread?
 *
 * A daemon thread runs in the background to support other threads.
 * It does NOT keep the JVM alive.
 *
 * When all user (non-daemon) threads finish → JVM exits
 * → daemon threads are killed abruptly (no graceful guarantee).
 *
 * Think: “helper / service” threads, not “business-critical” workers.
 *
 * ────────────────────────────────────────
 * Key points
 *
 * 1) Default: new Thread() is a USER (non-daemon) thread.
 * 2) setDaemon(true) must be called BEFORE start().
 *    After start() → IllegalThreadStateException.
 * 3) JVM exits when no user threads remain (daemons alone are not enough).
 * 4) Do NOT use daemons for critical work (DB write, file save, payment).
 *    They can die mid-operation when JVM shuts down.
 * 5) Child threads inherit daemon status from the parent thread that creates them.
 * 6) setDaemon(true) does NOT automatically lower priority.
 *    Priority is separate (setPriority). Default is still NORM_PRIORITY.
 * 7) For cleanup before exit → prefer Runtime.addShutdownHook(...),
 *    not “hope the daemon finishes”.
 *
 * ────────────────────────────────────────
 * User thread vs Daemon thread
 *
 * | Point              | User (non-daemon)     | Daemon                          |
 * | ------------------ | --------------------- | ------------------------------- |
 * | Keeps JVM alive?   | Yes                   | No                              |
 * | Typical role       | Main business work    | Background support              |
 * | On JVM exit        | Finishes / interrupted with care in apps | May be aborted suddenly |
 * | Default for Thread | Yes (default)         | Only if setDaemon(true)         |
 *
 * Examples of daemon-like work:
 * - JVM GC threads (internal)
 * - background metrics/logging helpers
 * - optional heartbeats / cache cleaners that are safe to drop
 *
 * ────────────────────────────────────────
 * Interview Q&A
 *
 * Q: What is a daemon thread?
 * A: Background thread that supports others and does not prevent JVM exit
 *    when all user threads are done.
 *
 * Q: Difference between user and daemon thread?
 * A: User threads keep JVM alive; daemon threads do not. When last user
 *    thread ends, JVM exits and daemons are terminated.
 *
 * Q: Can we make main thread daemon?
 * A: No usefully — main is started by JVM as a user thread; setDaemon on
 *    current running thread is not how apps convert main.
 *    (setDaemon only before start on threads you create.)
 *
 * Q: What if setDaemon(true) after start()?
 * A: IllegalThreadStateException.
 *
 * Q: Should a daemon write important data?
 * A: No. Use user threads / shutdown hooks for critical cleanup.
 *
 * One-liner:
 * “Daemon threads are background helpers; they die when all user threads
 *  finish, so never put critical work only on a daemon.”
 */
public class DaemonThread {

    public static void main(String[] args) {
        Thread daemonThread = new Thread(() -> {
            while (true) {
                System.out.println("Daemon thread running in background... "
                        + Thread.currentThread().getName()
                        + " | isDaemon=" + Thread.currentThread().isDaemon());
                try {
                    Thread.sleep(500);
                } catch (InterruptedException e) {
                    // If interrupted, exit loop cleanly
                    Thread.currentThread().interrupt();
                    break;
                }
            }
        }, "demo-daemon");

        // MUST be before start()
        daemonThread.setDaemon(true);
        daemonThread.start();

        try {
            Thread.sleep(2000); // main (user thread) runs 2 seconds
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }

        System.out.println("Main thread finished execution | isDaemon="
                + Thread.currentThread().isDaemon());
        // After main ends (and no other user threads remain),
        // JVM exits and the daemon is terminated even if still in while(true).
    }
}

/*
 * Expected behavior:
 * - Prints daemon messages for ~2 seconds
 * - Then prints main finished
 * - Process exits soon after (daemon infinite loop does NOT keep JVM alive)
 *
 * Contrast test (interview):
 * If you comment out setDaemon(true), the infinite loop keeps JVM running forever.
 */
