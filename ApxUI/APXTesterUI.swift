import SwiftUI
import Foundation

// MARK: - ViewModel / Controller
class CommandRunner: ObservableObject {
    @Published var outputLog: String = "Welcome to APX Tester SwiftUI Native Engine!\nSelect a tool from the sidebar and configure your execution parameters.\n\n"
    @Published var isRunning: Bool = false
    
    private var process: Process?
    
    func runCommand(args: [String]) {
        self.outputLog += ">>> Executing: ./bin/apx-toolkit \(args.joined(separator: " "))\n"
        self.isRunning = true
        
        DispatchQueue.global(qos: .userInitiated).async {
            let proc = Process()
            self.process = proc
            
            // Hardcode absolute workspace path since Mac `.app` bundles execute from arbitrary Sandbox roots
            let workspace = "/Users/michaelshires/MichaelPlayground/APX_Tester"
            proc.currentDirectoryURL = URL(fileURLWithPath: workspace)
            proc.executableURL = URL(fileURLWithPath: workspace + "/bin/apx-toolkit")
            
            proc.arguments = args
            
            let pipe = Pipe()
            proc.standardOutput = pipe
            proc.standardError = pipe
            
            let outHandle = pipe.fileHandleForReading
            outHandle.readabilityHandler = { pipe in
                if let line = String(data: pipe.availableData, encoding: .utf8), !line.isEmpty {
                    DispatchQueue.main.async {
                        self.outputLog += line
                    }
                }
            }
            
            do {
                try proc.run()
                proc.waitUntilExit()
                DispatchQueue.main.async {
                    self.outputLog += "\n[Process Terminated with Code \(proc.terminationStatus)]\n\n"
                    self.isRunning = false
                }
            } catch {
                DispatchQueue.main.async {
                    self.outputLog += "\n[Error: Failed to launch backend binary! Ensure apx-toolkit is executable.]\n"
                    self.isRunning = false
                }
            }
        }
    }
    
    func terminate() {
        process?.terminate()
        isRunning = false
        outputLog += "\n[Process Force Killed by User]\n\n"
    }
}

// MARK: - User Interface
struct ContentView: View {
    @StateObject var runner = CommandRunner()
    
    @State private var selectedTool: String? = "Fuzzer"
    @State private var targetFile: String = "src/apx_analyzer/sample_apx.td"
    @State private var kValue: String = "10"
    
    let tools = [
        "Fuzzer", 
        "Bisection Tracker", 
        "CFG Synthesizer", 
        "Cross Compiler Eval", 
        "Taint Execution", 
        "Semantic Equivalence", 
        "TableGen Z3 Proofs", 
        "ML-ISel AI Training"
    ]
    
    var body: some View {
        NavigationSplitView {
            // Sidebar Navigation
            List(tools, id: \.self, selection: $selectedTool) { tool in
                Text(tool)
                    .font(.headline)
                    .padding(.vertical, 4)
            }
            .navigationSplitViewColumnWidth(min: 220, ideal: 250)
            .navigationTitle("APX Toolkit")
        } detail: {
            if let tool = selectedTool {
                detailView(for: tool)
            } else {
                Text("Select an APX Tool from the Sidebar")
                    .foregroundColor(.secondary)
            }
        }
    }
    
    @ViewBuilder
    func detailView(for tool: String) -> some View {
        VStack(spacing: 0) {
            // Header
            HStack {
                VStack(alignment: .leading) {
                    Text(tool)
                        .font(.system(size: 28, weight: .bold, design: .rounded))
                    Text("APX Architectural Analytics Engine")
                        .font(.subheadline)
                        .foregroundColor(.secondary)
                }
                Spacer()
                
                if runner.isRunning {
                    ProgressView()
                        .scaleEffect(1.2)
                        .padding(.trailing, 10)
                }
            }
            .padding()
            .background(Color(NSColor.controlBackgroundColor))
            
            Divider()
            
            // Configuration Form
            Form {
                if ["Bisection Tracker", "Cross Compiler Eval", "Taint Execution", "Semantic Equivalence", "TableGen Z3 Proofs"].contains(tool) {
                    Section(header: Text("Target Specification")) {
                        TextField("File Path:", text: $targetFile)
                            .textFieldStyle(RoundedBorderTextFieldStyle())
                    }
                }
                
                if tool == "CFG Synthesizer" {
                    Section(header: Text("Mathematics Constraint")) {
                        TextField("Interference Limit (K):", text: $kValue)
                            .textFieldStyle(RoundedBorderTextFieldStyle())
                    }
                }
            }
            .padding()
            .frame(maxHeight: 150)
            
            // Execution Controls
            HStack {
                Button(action: {
                    executeSelectedTool(tool: tool)
                }) {
                    Text("Execute Payload")
                        .fontWeight(.semibold)
                        .frame(width: 150)
                }
                .buttonStyle(.borderedProminent)
                .controlSize(.large)
                .disabled(runner.isRunning)
                
                if runner.isRunning {
                    Button(action: {
                        runner.terminate()
                    }) {
                        Text("Halt")
                            .fontWeight(.bold)
                            .foregroundColor(.red)
                    }
                    .buttonStyle(.bordered)
                    .controlSize(.large)
                }
            }
            .padding(.bottom, 10)
            
            Divider()
            
            // Live Terminal Log View
            ScrollViewReader { proxy in
                ScrollView {
                    Text(runner.outputLog)
                        .font(.system(.body, design: .monospaced))
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding()
                        .id("BottomID")
                }
                .background(Color.black.opacity(0.85))
                .foregroundColor(Color.green)
                .onChange(of: runner.outputLog) {
                    withAnimation {
                        proxy.scrollTo("BottomID", anchor: .bottom)
                    }
                }
            }
        }
        .frame(minWidth: 600, minHeight: 500)
    }
    
    // Command Parser logic
    func executeSelectedTool(tool: String) {
        var args: [String] = []
        switch tool {
        case "Fuzzer": args = ["fuzz"]
        case "Bisection Tracker": args = ["bisect", targetFile]
        case "CFG Synthesizer": args = ["synth", kValue]
        case "Cross Compiler Eval": args = ["cross", targetFile]
        case "Taint Execution": args = ["taint", targetFile]
        case "Semantic Equivalence": args = ["semantic", targetFile]
        case "TableGen Z3 Proofs": args = ["tablegen", targetFile]
        case "ML-ISel AI Training": args = ["train-ai"]
        default: break
        }
        runner.runCommand(args: args)
    }
}

// MARK: - Application Entry Point
@main
struct APXTesterApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
                .preferredColorScheme(.dark)
        }
        .windowStyle(HiddenTitleBarWindowStyle())
        .commands {
            SidebarCommands()
        }
    }
}
