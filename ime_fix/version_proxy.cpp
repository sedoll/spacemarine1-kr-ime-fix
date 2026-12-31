#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <imm.h>

#pragma comment(lib, "imm32.lib")

static HMODULE g_realVersion = NULL;
static INIT_ONCE g_initOnce = INIT_ONCE_STATIC_INIT;

static FARPROC g_procs[17] = { 0 };

static const char* const kNames[17] = {
    "GetFileVersionInfoA",
    "GetFileVersionInfoByHandle",
    "GetFileVersionInfoExA",
    "GetFileVersionInfoExW",
    "GetFileVersionInfoSizeA",
    "GetFileVersionInfoSizeExA",
    "GetFileVersionInfoSizeExW",
    "GetFileVersionInfoSizeW",
    "GetFileVersionInfoW",
    "VerFindFileA",
    "VerFindFileW",
    "VerInstallFileA",
    "VerInstallFileW",
    "VerLanguageNameA",
    "VerLanguageNameW",
    "VerQueryValueA",
    "VerQueryValueW"
};

static BOOL CALLBACK InitRealVersion(PINIT_ONCE, PVOID, PVOID*) {
    wchar_t sysDir[MAX_PATH];
    UINT len = GetSystemDirectoryW(sysDir, MAX_PATH);
    if (len == 0 || len + 13 >= MAX_PATH) {
        return FALSE;
    }
    wchar_t dllPath[MAX_PATH];
    lstrcpyW(dllPath, sysDir);
    lstrcatW(dllPath, L"\\version.dll");

    g_realVersion = LoadLibraryW(dllPath);
    if (!g_realVersion) {
        return FALSE;
    }
    for (int i = 0; i < 17; ++i) {
        g_procs[i] = GetProcAddress(g_realVersion, kNames[i]);
    }
    return TRUE;
}

static FARPROC __stdcall EnsureProc(int index) {
    InitOnceExecuteOnce(&g_initOnce, InitRealVersion, NULL, NULL);
    return g_procs[index];
}

#define DEFINE_PROXY(idx, name) \
    extern "C" __declspec(naked) void Proxy_##name() { \
        __asm { push idx } \
        __asm { call EnsureProc } \
        __asm { jmp eax } \
    }

DEFINE_PROXY(0,  GetFileVersionInfoA)
DEFINE_PROXY(1,  GetFileVersionInfoByHandle)
DEFINE_PROXY(2,  GetFileVersionInfoExA)
DEFINE_PROXY(3,  GetFileVersionInfoExW)
DEFINE_PROXY(4,  GetFileVersionInfoSizeA)
DEFINE_PROXY(5,  GetFileVersionInfoSizeExA)
DEFINE_PROXY(6,  GetFileVersionInfoSizeExW)
DEFINE_PROXY(7,  GetFileVersionInfoSizeW)
DEFINE_PROXY(8,  GetFileVersionInfoW)
DEFINE_PROXY(9,  VerFindFileA)
DEFINE_PROXY(10, VerFindFileW)
DEFINE_PROXY(11, VerInstallFileA)
DEFINE_PROXY(12, VerInstallFileW)
DEFINE_PROXY(13, VerLanguageNameA)
DEFINE_PROXY(14, VerLanguageNameW)
DEFINE_PROXY(15, VerQueryValueA)
DEFINE_PROXY(16, VerQueryValueW)

BOOL WINAPI DllMain(HINSTANCE hinstDLL, DWORD fdwReason, LPVOID lpvReserved) {
    if (fdwReason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hinstDLL);
        // Disable both legacy IMM32 IME and Windows 11 Text Services Framework (TSF)
        // for all threads in this process before any windows are created.
        ImmDisableIME((DWORD)-1);
        ImmDisableTextFrameService((DWORD)-1);
    } else if (fdwReason == DLL_PROCESS_DETACH && lpvReserved == NULL) {
        if (g_realVersion) {
            FreeLibrary(g_realVersion);
            g_realVersion = NULL;
        }
    }
    return TRUE;
}
