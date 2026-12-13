package JavaQuestions.Threading_Concurrency;

import java.util.concurrent.*;

/**
 * Ways to implement / start threads in Java (demo)
 *
 * Related notes:
 *   `Runnable vs Thread`
 *   `start() and run()`
 *   `ways of threads usage`
 *   `ExecutorService`
 *   `callable vs future`
 *   `thread priority`
 *   `Threads_LifeCycle`
 *   `virtual threads`
 *
 * Two classic ways to define work:
 *   1) implements Runnable   ← preferred
 *   2) extends Thread
 *
 * Also common:
 *   anonymous Runnable, lambda, ExecutorService, Callable+Future,
 *   virtual threads (Java 21)
 *
 * start() vs run():
 *   start() → new thread, JVM calls run()
 *   run()   → normal method call on current thread (no new thread)
 *
 * Thread states (quick):
 *   NEW → RUNNABLE → BLOCKED / WAITING / TIMED_WAITING → TERMINATED
 *   Full explanation: `Threads_LifeCycle`
 */
public class ThreadImplementation {

    public static void main(String[] args) throws Exception {
        // main is also a user thread. It starts others, then can finish.
        // Daemon rules / lifecycle: see DaemonThread + Threads_LifeCycle notes.

        demoRunnable();
        demoExtendThread();
        demoAnonymousRunnable();
        demoLambda();
        demoExecutorRunnable();
        demoCallableFuture();
        demoVirtualThread(); // Java 21+

        System.out.println("Main finished starting demos: " + Thread.currentThread().getName());
    }

    /** 1) implements Runnable (preferred) */
    private static void demoRunnable() {
        System.out.println("\n=== Runnable ===");
        Runnable task = new MyRunnable();
        Thread thread = new Thread(task, "runnable-worker");
        thread.start(); // creates/schedules new thread → JVM calls run()
        // thread.run(); // WRONG if you wanted a new thread (runs on main)
    }

    /** 2) extends Thread */
    private static void demoExtendThread() {
        System.out.println("\n=== extends Thread ===");
        MyThread myThread = new MyThread();
        myThread.setName("extends-thread-worker");
        myThread.start();
        // Prefer Runnable in real apps (keeps inheritance free; works with pools)
    }

    /** 3) Anonymous Runnable */
    private static void demoAnonymousRunnable() {
        System.out.println("\n=== Anonymous Runnable ===");
        Thread thread = new Thread(new Runnable() {
            @Override
            public void run() {
                System.out.println("Anonymous running on " + Thread.currentThread().getName());
            }
        }, "anonymous-worker");
        thread.start();
    }

    /** 4) Lambda (Java 8+) */
    private static void demoLambda() {
        System.out.println("\n=== Lambda ===");
        Thread thread = new Thread(
                () -> System.out.println("Lambda running on " + Thread.currentThread().getName()),
                "lambda-worker"
        );
        thread.start();
    }

    /** 5) ExecutorService (production style for many tasks) */
    private static void demoExecutorRunnable() throws InterruptedException {
        System.out.println("\n=== ExecutorService ===");
        ExecutorService executor = Executors.newFixedThreadPool(2);
        try {
            executor.execute(new MyRunnable());                 // no Future
            executor.submit(() -> System.out.println(
                    "Pool task on " + Thread.currentThread().getName()));
        } finally {
            executor.shutdown();
            executor.awaitTermination(2, TimeUnit.SECONDS);
        }
    }

    /** 6) Callable + Future (task returns a result) */
    private static void demoCallableFuture() throws Exception {
        System.out.println("\n=== Callable + Future ===");
        ExecutorService executor = Executors.newSingleThreadExecutor();
        try {
            Callable<String> task = () -> "Thread result from "
                    + Thread.currentThread().getName();
            Future<String> future = executor.submit(task);
            System.out.println(future.get(2, TimeUnit.SECONDS));
        } finally {
            executor.shutdown();
            executor.awaitTermination(2, TimeUnit.SECONDS);
        }
    }

    /** 7) Virtual thread (Java 21) */
    private static void demoVirtualThread() throws InterruptedException {
        System.out.println("\n=== Virtual Thread (Java 21) ===");
        Thread vt = Thread.ofVirtual().name("virtual-worker").start(() ->
                System.out.println("Virtual running on " + Thread.currentThread()
                        + " | isVirtual=" + Thread.currentThread().isVirtual())
        );
        vt.join();
    }
}

class MyRunnable implements Runnable {
    @Override
    public void run() {
        System.out.println("MyRunnable on " + Thread.currentThread().getName());
    }
}

class MyThread extends Thread {
    @Override
    public void run() {
        System.out.println("MyThread on " + Thread.currentThread().getName());
    }
}
