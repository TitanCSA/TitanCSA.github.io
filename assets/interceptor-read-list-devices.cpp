#include "InterceptorRead.h"

#include <iostream>
#include <system_error>

int main()
{
    try {
        const auto devices = InterceptorRead::ListDevices();
        InterceptorRead::Close();
        std::cout << "READ driver answered. Observed endpoints: " << devices.size() << '\n';
        return 0;
    } catch (const std::system_error& error) {
        const int windowsError = error.code().value();
        std::cerr << "Windows " << windowsError << ": " << "ListDevices failed." << '\n';
        return windowsError == 2 ? 2 : 1;
    }
}
