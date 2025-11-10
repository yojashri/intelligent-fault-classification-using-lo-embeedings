import java.util.*;

public class Main {
    static int N, M;
    static char[][] grid;
    static boolean[][] isCable;
    static boolean[][] visitedRod;
    static final int[][] DIRECTIONS = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        N = sc.nextInt();
        M = sc.nextInt();
        sc.nextLine();

        grid = new char[N][M];
        for (int i = 0; i < N; i++) {
            grid[i] = sc.nextLine().toCharArray();
        }

        isCable = new boolean[N][M];

        // Step 1: Find real cable path connected to borders
        findCablePath();

        visitedRod = new boolean[N][M];
        int totalMinCuts = 0;

        // Step 2: Process each rod component
        for (int i = 0; i < N; i++) {
            for (int j = 0; j < M; j++) {
                // Check if it's an unvisited Rod Cell
                if (!visitedRod[i][j] && isRodCell(i, j)) {
                    totalMinCuts += processRod(i, j);
                }
            }
        }

        System.out.println(totalMinCuts);
        sc.close();
    }

    // --- Core Helper Methods ---

    /**
     * Identifies and marks all 'C' cells connected to the grid border using BFS.
     */
    static void findCablePath() {
        Queue<int[]> q = new LinkedList<>();

        // Add all border 'C' cells to the queue
        for (int i = 0; i < N; i++) {
            if (grid[i][0] == 'C') { q.add(new int[]{i, 0}); isCable[i][0] = true; }
            if (grid[i][M-1] == 'C') { q.add(new int[]{i, M-1}); isCable[i][M-1] = true; }
        }
        for (int j = 0; j < M; j++) {
            // Check inner border cells only if they haven't been added yet
            if (grid[0][j] == 'C' && !isCable[0][j]) { q.add(new int[]{0, j}); isCable[0][j] = true; }
            if (grid[N-1][j] == 'C' && !isCable[N-1][j]) { q.add(new int[]{N-1, j}); isCable[N-1][j] = true; }
        }

        while (!q.isEmpty()) {
            int[] cur = q.poll();
            int r = cur[0], c = cur[1];

            for (int[] d : DIRECTIONS) {
                int nr = r + d[0], nc = c + d[1];
                if (nr >= 0 && nr < N && nc >= 0 && nc < M && 
                    !isCable[nr][nc] && grid[nr][nc] == 'C') {
                    isCable[nr][nc] = true;
                    q.add(new int[]{nr, nc});
                }
            }
        }
    }

    /**
     * Determines if a cell belongs to a Rod Component.
     * This includes 'R' cells and 'C' cells NOT connected to the border cable.
     */
    static boolean isRodCell(int r, int c) {
        return grid[r][c] == 'R' || (grid[r][c] == 'C' && !isCable[r][c]);
    }

    /**
     * Uses BFS to find the size of the Rod Component starting at (r, c)
     * and calculates the minimum cuts required.
     */
    static int processRod(int r, int c) {
        Queue<int[]> q = new LinkedList<>();
        q.add(new int[]{r, c});
        visitedRod[r][c] = true;

        int rodAbove = 0; // Count of 'R' cells in the component
        int cableAbove = 0; // Count of non-cable 'C' cells in the component

        while (!q.isEmpty()) {
            int[] cur = q.poll();
            int x = cur[0], y = cur[1];

            if (grid[x][y] == 'R') {
                rodAbove++;
            } else { // It must be a non-cable 'C'
                cableAbove++;
            }

            for (int[] d : DIRECTIONS) {
                int nx = x + d[0], ny = y + d[1];
                if (nx >= 0 && nx < N && ny >= 0 && ny < M && 
                    !visitedRod[nx][ny] && isRodCell(nx, ny)) {
                    visitedRod[nx][ny] = true;
                    q.add(new int[]{nx, ny});
                }
            }
        }

        // The minimum cuts required for this component is the minimum of the two types of cells
        return Math.min(rodAbove, cableAbove);
    }
}