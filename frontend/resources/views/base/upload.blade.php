@extends('base.app')

@section('header_title', 'Master Data')

@section('content')

    @php
        $currentFilenames = [];
        $currentFileCount = 0;
        $currentLabel = '';

        if ($file) {
            $currentFilenames = $file['filenames'] ?? (!empty($file['filename']) ? [$file['filename']] : []);
            $currentFileCount = $file['file_count'] ?? count($currentFilenames);
            $currentLabel = $currentFileCount > 1
                ? $currentFileCount . ' file (' . ($file['filename'] ?? '') . ')'
                : ($file['filename'] ?? '');
        }
    @endphp

    <form id="upload-form" method="POST" action="{{ route('base.upload') }}"
        enctype="multipart/form-data" data-has-file="{{ $file ? '1' : '0' }}">
        @csrf
        <input type="file" id="file-input" name="files[]" accept=".xlsx,.xls" multiple class="hidden">
    </form>

    <!-- teks sukses -->
    @if (session('success'))
        <div class="mb-5 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-700">
            {{ session('success') }}
        </div>
    @endif

    <!-- eror gagal upload (file, files, files.*) -->
    @if ($errors->any())
        <div class="mb-5 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600">
            @if ($errors->count() === 1)
                {{ $errors->first() }}
            @else
                <ul class="list-disc space-y-1 pl-5">
                    @foreach ($errors->all() as $error)
                        <li>{{ $error }}</li>
                    @endforeach
                </ul>
            @endif
        </div>
    @endif

    <!-- eror validasi di browser -->
    <div id="client-error" hidden
        class="mb-5 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600">
    </div>

    <!--  -->
    <!-- Data saat ini -->
    @if ($file)
        <div class="mb-8 flex flex-col gap-4 rounded-xl border border-gray-200/60 bg-white p-6 shadow-xs sm:flex-row sm:items-center sm:justify-between">
            <div class="flex min-w-0 items-center gap-4">
                <div class="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-blue-50 text-[#0F294A]">
                    <svg class="h-6 w-6" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round"
                            d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Zm0 0v5h5" />
                    </svg>
                </div>
                <div class="min-w-0">
                    <p class="text-sm text-gray-500">Data saat ini</p>
                    @if ($currentFileCount > 1)
                        <p class="font-semibold text-[#0F294A]">{{ $currentFileCount }} file digabung</p>
                        <div class="mt-1.5 flex flex-wrap gap-1.5">
                            @foreach ($currentFilenames as $fname)
                                <span class="max-w-xs truncate rounded-md bg-blue-50 px-2 py-0.5 text-xs font-medium text-[#0F294A]"
                                    title="{{ $fname }}">
                                    {{ $fname }}
                                </span>
                            @endforeach
                        </div>
                    @else
                        <p class="truncate font-semibold text-[#0F294A]"
                            title="{{ $currentFilenames[0] ?? ($file['filename'] ?? '') }}">
                            {{ $currentFilenames[0] ?? ($file['filename'] ?? '') }}
                        </p>
                    @endif
                    <p class="mt-1 text-sm text-gray-500">
                        Diupload {{ \Carbon\Carbon::parse($file['uploaded_at'])->format('d/m/Y H:i') }}
                        &middot; {{ number_format($file['total_rows']) }} baris
                    </p>
                </div>
            </div>

            <!-- button ganti file dan delete -->
            <div class="flex shrink-0 items-center gap-2">
                <button type="button" data-upload-trigger
                    class="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-[#0F294A] px-4 py-2.5 text-sm font-medium text-white
                        transition hover:bg-[#16396a] focus:outline-none focus:ring-2 focus:ring-[#2B72D6]/40 disabled:cursor-not-allowed disabled:opacity-60 cursor-pointer">
                    <svg class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2M7 9l5-5 5 5M12 4v12" />
                    </svg>
                    <span data-upload-label>Ganti File</span>
                </button>

                <form id="delete-form" method="POST" action="{{ route('base.upload.destroy') }}">
                    @csrf
                    @method('DELETE')
                    <button type="button" id="delete-open"
                        class="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-red-600 px-4 py-2.5 text-sm font-medium text-white
                        transition hover:bg-red-500 disabled:opacity-60 cursor-pointer">
                        <svg class="inline-flex h-4 w-4" fill="none" stroke="#FFFFFF" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" d="m14.74 9-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 0 1-2.244 2.077H8.084a2.25 2.25 0 0 1-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 0 0-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 0 1 3.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 0 0-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 0 0-7.5 0" />
                        </svg>

                        <span>Hapus</span>
                    </button>
                </form>
            </div>
        </div>
    @else
        <!--  -->
        <!-- Data masih kosong -->
        <div class="border border-gray-200 rounded-xl flex flex-col items-center justify-center py-6 text-center mb-10">
            <div class="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-blue-100 text-[#0F294A] opacity-50">
                <svg class="h-6 w-6" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Zm0 0v5h5" />
                </svg>
            </div>
            <p class="text-sm font-medium text-[#0F294A] opacity-40">Belum ada data</p>
        </div>

        <!-- Upload -->
        <div class="mb-6 flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-gray-300 bg-white px-6 py-14 text-center">
            <div class="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-blue-50 text-[#0F294A]">
                <svg class="h-7 w-7" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2M7 9l5-5 5 5M12 4v12" />
                </svg>
            </div>
            <p class="font-semibold text-[#0F294A]">Upload</p>
            <p class="mt-1 max-w-sm text-sm text-gray-500">
                Upload satu atau beberapa file Excel (.xlsx atau .xls, maksimal 10 MB per file) untuk mulai melihat dan menggunakan data
            </p>
            <button type="button" data-upload-trigger
                class="mt-5 inline-flex items-center gap-2 rounded-lg bg-[#0F294A] px-4 py-2.5 text-sm font-medium text-white
                    transition hover:bg-[#16396a] focus:outline-none focus:ring-2 focus:ring-[#2B72D6]/40 disabled:cursor-not-allowed disabled:opacity-60 cursor-pointer">
                <svg class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2M7 9l5-5 5 5M12 4v12" />
                </svg>
                <span data-upload-label>Upload File</span>
            </button>
        </div>
    @endif


    <!-- Ringkasan hasil uploadnya -->
    <!-- hanya show kl pas upload -->
    @if (session('upload_summary'))
        @php
            $s = session('upload_summary');
            $dupFiles = $s['file_duplikat'] ?? [];
            $dupFileCount = $s['jumlah_file_duplikat'] ?? count($dupFiles);
            $dupRowCount = $s['jumlah_duplikat'] ?? 0;
            $hasDuplicates = ($s['ada_duplikat'] ?? false) || $dupFileCount > 0 || $dupRowCount > 0;
        @endphp
        <div class="mb-6 rounded-xl border border-gray-200/60 bg-white p-6 shadow-xs">
            <h3 class="mb-4 font-semibold text-[#0F294A]">Ringkasan hasil upload</h3>

            @if ($hasDuplicates)
                <div class="mb-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
                    <p class="font-medium">Duplikat terdeteksi dan dilewati:</p>
                    <ul class="mt-1 list-disc space-y-0.5 pl-5">
                        @if ($dupFileCount > 0)
                            <li>{{ $dupFileCount }} file memiliki isi identik dengan file lain dalam batch ini.</li>
                        @endif
                        @if ($dupRowCount > 0)
                            <li>{{ $dupRowCount }} baris duplikat ditemukan dan tidak dihitung ulang.</li>
                        @endif
                    </ul>
                </div>
            @endif

            <div class="grid grid-cols-2 gap-3 text-center sm:grid-cols-5">
                <div class="rounded-lg bg-blue-50/70 p-3">
                    <p class="text-xl font-semibold text-[#0F294A]">{{ $s['jumlah_file'] ?? 1 }}</p>
                    <p class="text-xs text-gray-500">File diunggah</p>
                </div>
                <div class="rounded-lg bg-[#2B72D6]/5 p-3">
                    <p class="text-xl font-semibold text-[#0F294A]">{{ $s['jumlah_baris'] ?? 0 }}</p>
                    <p class="text-xs text-gray-500">Total baris</p>
                </div>
                <div class="rounded-lg bg-green-50 p-3">
                    <p class="text-xl font-semibold text-green-700">{{ $s['jumlah_diproses'] ?? 0 }}</p>
                    <p class="text-xs text-green-700/80">Berhasil diproses</p>
                </div>
                <div class="rounded-lg {{ $dupRowCount > 0 || $dupFileCount > 0 ? 'bg-amber-50' : 'bg-gray-50' }} p-3">
                    <p class="text-xl font-semibold {{ $dupRowCount > 0 || $dupFileCount > 0 ? 'text-amber-700' : 'text-[#0F294A]' }}">
                        {{ $dupRowCount }}
                    </p>
                    <p class="text-xs {{ $dupRowCount > 0 || $dupFileCount > 0 ? 'text-amber-700/80' : 'text-gray-500' }}">Baris duplikat</p>
                </div>
                <div class="rounded-lg {{ ($s['jumlah_dilewati'] ?? 0) > 0 ? 'bg-red-50' : 'bg-gray-50' }} p-3">
                    <p class="text-xl font-semibold {{ ($s['jumlah_dilewati'] ?? 0) > 0 ? 'text-red-700' : 'text-[#0F294A]' }}">
                        {{ $s['jumlah_dilewati'] ?? 0 }}
                    </p>
                    <p class="text-xs {{ ($s['jumlah_dilewati'] ?? 0) > 0 ? 'text-red-700/80' : 'text-gray-500' }}">Error/invalid</p>
                </div>
            </div>

            @if (!empty($s['detail_file']) && count($s['detail_file']) > 1)
                <div class="mt-4 overflow-x-auto rounded-lg border border-gray-100">
                    <table class="w-full text-left text-xs">
                        <thead class="bg-gray-50 text-gray-600">
                            <tr>
                                <th class="px-3 py-2 font-medium">Nama File</th>
                                <th class="px-3 py-2 font-medium">Status</th>
                                <th class="px-3 py-2 text-right font-medium">Baris</th>
                                <th class="px-3 py-2 text-right font-medium">Diproses</th>
                                <th class="px-3 py-2 text-right font-medium">Duplikat</th>
                                <th class="px-3 py-2 text-right font-medium">Error</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y divide-gray-100 text-[#0F294A]">
                            @foreach ($s['detail_file'] as $df)
                                @php
                                    $st = $df['status'] ?? 'ok';
                                    [$badgeLabel, $badgeClass] = match ($st) {
                                        'duplikat_file' => ['Duplikat file', 'bg-amber-100 text-amber-800'],
                                        'duplikat_konten' => ['Duplikat konten', 'bg-amber-100 text-amber-800'],
                                        'sebagian_duplikat' => ['Sebagian duplikat', 'bg-amber-50 text-amber-700'],
                                        default => ['OK', 'bg-green-50 text-green-700'],
                                    };
                                @endphp
                                <tr>
                                    <td class="max-w-xs truncate px-3 py-2 font-medium" title="{{ $df['filename'] ?? '' }}">
                                        {{ $df['filename'] ?? '-' }}
                                        @if (!empty($df['duplikat_dari']))
                                            <p class="truncate text-[11px] font-normal text-gray-500">
                                                sama dengan: {{ $df['duplikat_dari'] }}
                                            </p>
                                        @endif
                                    </td>
                                    <td class="px-3 py-2">
                                        <span class="whitespace-nowrap rounded-full px-2 py-0.5 text-[11px] font-medium {{ $badgeClass }}">
                                            {{ $badgeLabel }}
                                        </span>
                                    </td>
                                    <td class="px-3 py-2 text-right">{{ $df['jumlah_baris'] ?? 0 }}</td>
                                    <td class="px-3 py-2 text-right text-green-700">{{ $df['jumlah_diproses'] ?? 0 }}</td>
                                    <td class="px-3 py-2 text-right {{ ($df['jumlah_duplikat'] ?? 0) > 0 ? 'text-amber-700' : 'text-gray-500' }}">
                                        {{ $df['jumlah_duplikat'] ?? 0 }}
                                    </td>
                                    <td class="px-3 py-2 text-right {{ ($df['jumlah_dilewati'] ?? 0) > 0 ? 'text-red-700' : 'text-gray-500' }}">
                                        {{ $df['jumlah_dilewati'] ?? 0 }}
                                    </td>
                                </tr>
                            @endforeach
                        </tbody>
                    </table>
                </div>
            @endif

            @if (!empty($dupFiles))
                <details class="mt-4 text-sm">
                    <summary class="cursor-pointer font-medium text-amber-700">
                        Lihat file duplikat ({{ count($dupFiles) }})
                    </summary>
                    <ul class="mt-2 list-disc space-y-1 pl-5 text-gray-600">
                        @foreach ($dupFiles as $df)
                            <li>
                                <span class="font-medium">{{ $df['filename'] }}</span>
                                identik dengan <span class="font-medium">{{ $df['duplikat_dari'] }}</span>
                            </li>
                        @endforeach
                    </ul>
                </details>
            @endif

            @if (!empty($s['duplikat_detail']))
                <details class="mt-3 text-sm">
                    <summary class="cursor-pointer font-medium text-amber-700">
                        Lihat baris duplikat (menampilkan {{ count($s['duplikat_detail']) }} dari {{ $dupRowCount }})
                    </summary>
                    <ul class="mt-2 list-disc space-y-1 pl-5 text-gray-600">
                        @foreach ($s['duplikat_detail'] as $dupMsg)
                            <li>{{ $dupMsg }}</li>
                        @endforeach
                    </ul>
                </details>
            @endif

            @if (!empty($s['errors']))
                <details class="mt-3 text-sm">
                    <summary class="cursor-pointer font-medium text-red-700">
                        Lihat baris yang gagal diproses ({{ count($s['errors']) }})
                    </summary>
                    <ul class="mt-2 list-disc space-y-1 pl-5 text-gray-600">
                        @foreach ($s['errors'] as $err)
                            <li>{{ $err }}</li>
                        @endforeach
                    </ul>
                </details>
            @endif
        </div>
    @endif


    <!--  -->
    <!-- Tabel datanya -->
    @if ($file)
        @php $fade = !$showAll && $total > $previewLimit; @endphp

        <div class="overflow-hidden rounded-xl border border-gray-200/60 shadow-xs bg-white mb-10">
            <div class="flex items-center justify-between gap-3 border-b border-gray-100 px-4 py-4">
                <div>
                    <h3 class="font-semibold text-[#0F294A] mb-1">Data Responden</h3>
                    <p class="text-sm text-gray-500">
                        @if ($showAll && $paginator)
                            Menampilkan {{ $paginator->firstItem() }}–{{ $paginator->lastItem() }} dari {{ number_format($total) }} data
                        @elseif ($fade)
                            Pratinjau {{ number_format($total) }} data
                        @else
                            Menampilkan {{ count($rows) }} dari {{ number_format($total) }} data
                        @endif
                    </p>
                </div>

                <!-- Button untuk menampilkan data singkat -->
                @if ($showAll)
                    <a href="{{ route('base.upload.index') }}"
                        class="text-sm font-medium text-[#2B72D6] hover:underline">Tutup</a>
                @endif
            </div>

            <div class="relative">
                <div class="overflow-x-auto">
                    <table class="w-full text-left text-sm">
                        <thead class="bg-gray-50 text-gray-600">
                            <tr>
                                <th class="px-5 py-3 font-medium">No</th>
                                <th class="px-5 py-3 font-medium">Angkatan</th>
                                <th class="px-5 py-3 font-medium">Program Studi</th>
                                <th class="px-5 py-3 font-medium">Bidang Pekerjaan</th>
                                <th class="px-5 py-3 font-medium">Waktu Tunggu</th>
                                <th class="px-5 py-3 font-medium">Kesesuaian</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y divide-gray-100 text-[#0F294A]">
                            @php $start = $paginator ? $paginator->firstItem() : 1; @endphp
                            @forelse ($rows as $i => $row)
                                @php
                                    $badge = match ($row['kesesuaian'] ?? '') {
                                        'sesuai'          => 'bg-green-50 text-green-700',
                                        'sebagian sesuai' => 'bg-amber-50 text-amber-600',
                                        default           => 'bg-red-50 text-red-600',
                                    };
                                @endphp
                                <tr class="hover:bg-[#2B72D6]/5 transition">
                                    <td class="px-5 py-3 text-gray-500">{{ $start + $i }}</td>
                                    <td class="px-5 py-3">{{ $row['angkatan'] }}</td>
                                    <td class="px-5 py-3">{{ $row['prodi'] }}</td>
                                    <td class="px-5 py-3">{{ $row['bidang'] }}</td>
                                    <td class="px-5 py-3">{{ $row['waktu_tunggu'] }} bulan</td>
                                    <td class="px-5 py-3">
                                        <span class="rounded-full px-2.5 py-1 text-xs font-medium {{ $badge }}">
                                            {{ ucfirst($row['kesesuaian'] ?? '-') }}
                                        </span>
                                    </td>
                                </tr>
                            @empty
                                <tr>
                                    <td colspan="6" class="px-5 py-10 text-center text-gray-400">
                                        Tidak ada baris data yang berhasil diproses dari file yang diunggah
                                    </td>
                                </tr>
                            @endforelse
                        </tbody>
                    </table>
                </div>

                <!-- Show sedikit dan button show full -->
                @if ($fade)
                    <div class="pointer-events-none absolute inset-x-0 bottom-0 flex h-56 items-end justify-center
                                bg-gradient-to-t from-white via-white/80 to-transparent pb-6">
                        <a href="{{ route('base.upload.index', ['tampil' => 'semua']) }}"
                            class="pointer-events-auto inline-flex items-center gap-2 rounded-full border border-gray-200 bg-white px-5 py-2.5
                                text-sm font-medium text-[#0F294A] shadow-sm transition
                                hover:border-[#2B72D6] hover:text-[#2B72D6]">
                            Tampilkan Semua ({{ number_format($total) }} data)
                            <svg class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" d="m6 9 6 6 6-6" />
                            </svg>
                        </a>
                    </div>
                @endif
            </div>


            <!-- Pagination -->
            @if ($showAll && $paginator && $paginator->hasPages())
                @php
                    $cur  = $paginator->currentPage();
                    $last = $paginator->lastPage();
                    $from = max(1, $cur - 2);
                    $to   = min($last, $cur + 2);
                    $btn  = 'inline-flex h-9 min-w-9 items-center justify-center rounded-lg border px-3 text-sm transition';
                @endphp
                <nav class="flex flex-wrap items-center justify-center gap-1 border-t border-gray-100 px-5 py-4" aria-label="Pagination">
                    @if ($paginator->onFirstPage())
                        <span class="{{ $btn }} cursor-not-allowed border-gray-200 text-gray-300">Sebelumnya</span>
                    @else
                        <a href="{{ $paginator->previousPageUrl() }}" class="{{ $btn }} border-gray-200 text-[#0F294A] hover:bg-gray-50">Sebelumnya</a>
                    @endif

                    @if ($from > 1)
                        <a href="{{ $paginator->url(1) }}" class="{{ $btn }} border-gray-200 text-[#0F294A] hover:bg-gray-50">1</a>
                        @if ($from > 2)
                            <span class="px-1 text-gray-400">…</span>
                        @endif
                    @endif

                    @for ($p = $from; $p <= $to; $p++)
                        @if ($p === $cur)
                            <span aria-current="page" class="{{ $btn }} border-[#0F294A] bg-[#0F294A] text-white">{{ $p }}</span>
                        @else
                            <a href="{{ $paginator->url($p) }}" class="{{ $btn }} border-gray-200 text-[#0F294A] hover:bg-gray-50">{{ $p }}</a>
                        @endif
                    @endfor

                    @if ($to < $last)
                        @if ($to < $last - 1)
                            <span class="px-1 text-gray-400">…</span>
                        @endif
                        <a href="{{ $paginator->url($last) }}" class="{{ $btn }} border-gray-200 text-[#0F294A] hover:bg-gray-50">{{ $last }}</a>
                    @endif

                    @if ($paginator->hasMorePages())
                        <a href="{{ $paginator->nextPageUrl() }}" class="{{ $btn }} border-gray-200 text-[#0F294A] hover:bg-gray-50">Berikutnya</a>
                    @else
                        <span class="{{ $btn }} cursor-not-allowed border-gray-200 text-gray-300">Berikutnya</span>
                    @endif
                </nav>
            @endif
        </div>
    @endif


    <!-- Konfirmasi buat ganti file -->
    <dialog id="replace-dialog" class="m-auto w-full max-w-md rounded-xl p-0 backdrop:bg-black/40">
        <div class="p-6">
            <h3 class="text-lg font-semibold text-[#0F294A]">Ganti file data?</h3>
            <p class="mt-2 text-sm text-gray-600">
                Data dari
                <span class="break-words font-medium text-[#0F294A]">{{ $currentLabel }}</span>
                akan diganti dengan
                <span id="replace-new-name" class="break-words font-medium text-[#0F294A]"></span>.
                Data lama tidak bisa dikembalikan
            </p>
            <div class="mt-6 flex justify-end gap-2">
                <button type="button" id="replace-cancel"
                    class="rounded-lg border border-gray-200 px-4 py-2 text-sm text-[#0F294A] hover:bg-gray-50 cursor-pointer">
                    Batal
                </button>
                <button type="button" id="replace-confirm"
                    class="rounded-lg bg-[#0F294A] px-4 py-2 text-sm font-medium text-white hover:bg-[#16396a] cursor-pointer">
                    Ganti File
                </button>
            </div>
        </div>
    </dialog>

    @if ($file)
        <!-- Konfirmasi hapus data -->
        <dialog id="delete-dialog" class="m-auto w-full max-w-md rounded-xl p-0 backdrop:bg-black/40">
            <div class="p-6">
                <h3 class="text-lg font-semibold text-[#0F294A]">Hapus data?</h3>
                <p class="mt-2 text-sm text-gray-600">
                    Data dari
                    <span class="break-words font-medium text-[#0F294A]">{{ $currentLabel }}</span>
                    akan dihapus dan tidak bisa dikembalikan
                </p>
                <div class="mt-6 flex justify-end gap-2">
                    <button type="button" id="delete-cancel"
                        class="rounded-lg border border-gray-200 px-4 py-2 text-sm text-[#0F294A] hover:bg-gray-50 cursor-pointer">
                        Batal
                    </button>
                    <button type="button" id="delete-confirm"
                        class="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-60 cursor-pointer">
                        Hapus Data
                    </button>
                </div>
            </div>
        </dialog>
    @endif


    <script>
        // ===== GANTI FILE / UPLOAD (MULTI-FILE) =====
        (function () {
            const MAX_MB   = 10;
            const form     = document.getElementById('upload-form');
            const input    = document.getElementById('file-input');
            const dialog   = document.getElementById('replace-dialog');
            const newName  = document.getElementById('replace-new-name');
            const errBox   = document.getElementById('client-error');
            const triggers = document.querySelectorAll('[data-upload-trigger]');
            const hasFile  = form.dataset.hasFile === '1';
            let busy = false;

            function showErrors(messages) {
                errBox.textContent = '';
                if (messages.length === 1) {
                    errBox.textContent = messages[0];
                } else {
                    const ul = document.createElement('ul');
                    ul.className = 'list-disc space-y-1 pl-5';
                    messages.forEach(function (msg) {
                        const li = document.createElement('li');
                        li.textContent = msg;
                        ul.appendChild(li);
                    });
                    errBox.appendChild(ul);
                }
                errBox.hidden = false;
            }

            function startUpload() {
                const count = input.files.length;
                busy = true;
                triggers.forEach(function (btn) {
                    btn.disabled = true;
                    const label = btn.querySelector('[data-upload-label]');
                    if (label) {
                        label.textContent = count > 1
                            ? 'Memproses ' + count + ' file...'
                            : 'Memproses...';
                    }
                });
                form.submit();
            }

            triggers.forEach(function (btn) {
                btn.addEventListener('click', function () {
                    if (!busy) input.click();
                });
            });

            input.addEventListener('change', function () {
                errBox.hidden = true;
                const files = Array.from(input.files);
                if (files.length === 0) return;

                const errors = [];
                files.forEach(function (f) {
                    const ext = f.name.includes('.')
                        ? f.name.split('.').pop().toLowerCase()
                        : '';
                    if (ext !== 'xlsx' && ext !== 'xls') {
                        errors.push(f.name + ': format file harus .xlsx atau .xls.');
                    } else if (f.size > MAX_MB * 1024 * 1024) {
                        errors.push(f.name + ': ukuran file maksimal ' + MAX_MB + ' MB.');
                    }
                });

                if (errors.length > 0) {
                    showErrors(errors);
                    input.value = '';
                    return;
                }

                if (hasFile) {
                    newName.textContent = files.length === 1
                        ? files[0].name
                        : files.length + ' file (' + files.map(function (f) { return f.name; }).join(', ') + ')';
                    dialog.showModal();
                } else {
                    startUpload();
                }
            });

            document.getElementById('replace-confirm').addEventListener('click', function () {
                dialog.close();
                startUpload();
            });

            document.getElementById('replace-cancel').addEventListener('click', function () {
                dialog.close();
                input.value = '';
            });

            // tombol Esc
            dialog.addEventListener('cancel', function () {
                input.value = '';
            });
        })();


        // hapus data
        (function () {
            const dialog = document.getElementById('delete-dialog');
            const form   = document.getElementById('delete-form');
            const open   = document.getElementById('delete-open');
            if (!dialog || !form || !open) return;

            const confirmBtn = document.getElementById('delete-confirm');

            open.addEventListener('click', function () {
                dialog.showModal();
            });

            document.getElementById('delete-cancel').addEventListener('click', function () {
                dialog.close();
            });

            confirmBtn.addEventListener('click', function () {
                confirmBtn.disabled = true;
                confirmBtn.textContent = 'Menghapus...';
                form.submit();
            });
        })();
    </script>

@endsection