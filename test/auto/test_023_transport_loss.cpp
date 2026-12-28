// Drive the loopback peer in run_test_023.py through timeout and disconnect.
#include "libadb/libadb.h"
#include <chrono>
#include <iostream>

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    auto& client = libadb::Client::instance();
    libadb::Options options;
    options.auth.use_default_key_store = false;
    client.initialize(options);
    auto device = client.connect(argv[1]);
    if (!device || !device->is_online()) return 1;

    libadb::ShellOptions shell;
    shell.timeout = std::chrono::milliseconds(500);
    auto result = device->shell("wait", shell);
    if (result.status != libadb::Status::CommandTimeout || !device->is_online()) {
        std::cerr << "live transport: " << libadb::to_string(result.status) << '\n';
        return 1;
    }

    shell.timeout = std::chrono::seconds(15);
    for (const char* command : {"disconnect", "after_disconnect"}) {
        const auto start = std::chrono::steady_clock::now();
        result = device->shell(command, shell);
        if (result.status != libadb::Status::DeviceLost || device->is_online() ||
            std::chrono::steady_clock::now() - start > std::chrono::seconds(4)) {
            std::cerr << command << ": " << libadb::to_string(result.status) << '\n';
            return 1;
        }
    }
    device->close();
    client.shutdown();
    return 0;
}
