@extends('base.fitur3')

@section('dashboard-content')
    @if ($error)
        <p class="text-red-500">{{ $error }}</p>
    @else
        @php
            // KPI data
            $totalResponden = $kpi['total_responden'] ?? 0;
            $rataWaktu = $kpi['avg_waktu_tunggu_bulan'] ?? 0;
            $persenSesuai = $kpi['persen_sesuai'] ?? 0;
            $persenSebagian = $kpi['persen_sebagian'] ?? 0;
            $persenTidak = $kpi['persen_tidak'] ?? 0;

            // Workfield distribution data
            $bidangLabels = collect($distribusiBidang)->pluck('bidang')->values();
            $bidangJumlah = collect($distribusiBidang)->pluck('jumlah')->values();

            // Wait time distribution data
            $waktuLabels = collect($distribusiWaktu)->pluck('range')->values();
            $waktuJumlah = collect($distribusiWaktu)->pluck('jumlah')->values();

            // Job fit by major data
            $prodiLabels = collect($kesesuaianProdi)->pluck('prodi')->values();
            $sesuaiData = collect($kesesuaianProdi)->map(fn($row) => $row['sesuai'] ?? 0)->values();
            $sebagianData = collect($kesesuaianProdi)->map(fn($row) => $row['sebagian sesuai'] ?? 0)->values();
            $tidakData = collect($kesesuaianProdi)->map(fn($row) => $row['tidak sesuai'] ?? 0)->values();
        @endphp

        <!-- Global Filter -->
        <div class="bg-white rounded-lg p-6 mb-14 border border-gray-200">
            <div class="flex gap-2.5 mb-8">
                <svg class="w-8 h-8 shrink-0" fill="none" stroke="#0F294A" stroke-width="1" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M10.5 6h9.75M10.5 6a1.5 1.5 0 1 1-3 0m3 0a1.5 1.5 0 1 0-3 0M3.75 6H7.5m3 12h9.75m-9.75 0a1.5 1.5 0 0 1-3 0m3 0a1.5 1.5 0 0 0-3 0m-3.75 0H7.5m9-6h3.75m-3.75 0a1.5 1.5 0 0 1-3 0m3 0a1.5 1.5 0 0 0-3 0m-9.75 0h9.75" />
                </svg>

                <span class="text-[#0F294A] text-xl font-semibold">Global Filter</span>
            </div>

            <form method="GET">
                <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <!-- Class Filter -->
                    <div class="mb-4">
                        <label for="angkatan" class="block text-sm font-medium text-gray-600 mb-2">
                            Choose Class
                        </label>

                        <div class="relative">
                            <select name="angkatan" id="angkatan" onchange="this.form.submit()"
                                class="appearance-none w-full bg-gray-100 text-[#0F294A] px-4 py-2.5 pr-12 rounded-lg border border-transparent cursor-pointer transition
                                    hover:bg-gray-200/70
                                    focus:outline-none focus:bg-white focus:border-[#2B72D6] focus:ring-2 focus:ring-[#2B72D6]/20">
                                <option value="">All</option>
                                @foreach ($angkatanList as $tahun)
                                    <option value="{{ $tahun }}"
                                        @selected((string) $tahun === (string) $selectedAngkatan)>
                                        {{ $tahun }}
                                    </option>
                                @endforeach
                            </select>

                            <div class="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-4 text-gray-600">
                                <svg class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
                                </svg>
                            </div>
                        </div>
                    </div>

                    <!-- Workfield Filter -->
                    <div class="mb-4">
                        <label for="bidang_id" class="block text-sm font-medium text-gray-600 mb-2">
                            Choose Workfield
                        </label>

                        <div class="relative">
                            <select name="bidang_id" id="bidang_id" onchange="this.form.submit()"
                                class="appearance-none w-full bg-gray-100 text-[#0F294A] px-4 py-2.5 pr-12 rounded-lg border border-transparent cursor-pointer transition
                                    hover:bg-gray-200/70
                                    focus:outline-none focus:bg-white focus:border-[#2B72D6] focus:ring-2 focus:ring-[#2B72D6]/20">
                                <option value="">All</option>
                                @foreach ($bidangList as $b)
                                    <option value="{{ $b['bidang_id'] }}"
                                        @selected((string) $b['bidang_id'] === (string) $selectedBidangId)>
                                        {{ $b['nama_bidang'] }}
                                    </option>
                                @endforeach
                            </select>

                            <div class="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-4 text-gray-600">
                                <svg class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
                                </svg>
                            </div>
                        </div>
                    </div>
                </div>
            </form>
        </div>

        <!-- KPI Summary -->
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-10 mb-8 justify-items-center
                rounded-lg bg-white px-2 py-6 border border-gray-200/60 shadow-xs">
            <!-- Total Respondents -->
            <div>
                <p class="text-sm text-[#0F294A] font-medium mb-2">
                    Total Respondents
                </p>
                <h2 class="text-4xl font-semibold text-[#0F294A]">
                    {{ number_format($totalResponden) }}
                </h2>
            </div>

            <!-- Average Wait Time -->
            <div class="border-l border-gray-300 px-10">
                <p class="text-sm text-[#0F294A] font-medium mb-2">
                    Average Wait Time
                </p>
                <h2 class="text-4xl font-semibold text-[#0F294A]">
                    {{ number_format($rataWaktu, 2) }}
                    <span class="text-base font-normal ml-1">mo</span>
                </h2>
            </div>

            <!-- Matched -->
            <div class="border-l border-gray-300 px-10">
                <p class="text-sm text-[#0F294A] font-medium mb-2">
                    Matched
                </p>
                <h2 class="text-4xl font-semibold text-[#2E9E6B]">
                    {{ number_format($persenSesuai, 1) }}%
                </h2>
            </div>

            <!-- Partially Matched -->
            <div class="border-l border-gray-300 px-10">
                <p class="text-sm text-[#0F294A] font-medium mb-2">
                    Partially Matched
                </p>
                <h2 class="text-4xl font-semibold text-[#F59E0B]">
                    {{ number_format($persenSebagian, 1) }}%
                </h2>
            </div>

            <!-- Unmatched -->
            <div class="border-l border-gray-300 px-10">
                <p class="text-sm text-[#0F294A] font-medium mb-2">
                    Unmatched
                </p>
                <h2 class="text-4xl font-semibold text-[#e73841]">
                    {{ number_format($persenTidak, 1) }}%
                </h2>
            </div>
        </div>

        <!-- Workfield & Wait Time Distribution Charts -->
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
            <div class="bg-white min-w-0 p-4 rounded-xl border border-gray-200/60 shadow-xs">
                <h3 class="text-[#0F294A] text-lg font-semibold mb-6">
                    Workfield Distribution
                </h3>
                <div class="relative w-full h-[360px]">
                    <canvas id="bidangChart"></canvas>
                </div>
            </div>

            <div class="bg-white min-w-0 p-4 rounded-xl border border-gray-200/60 shadow-xs">
                <h3 class="text-[#0F294A] text-lg font-semibold mb-6">
                    Wait Time Distribution
                </h3>
                <div class="relative w-full h-[360px]">
                    <canvas id="waktuChart"></canvas>
                </div>
            </div>
        </div>

        <!-- Job Fit Distribution Chart -->
        <div class="w-full bg-white rounded-xl p-4 mb-8 border border-gray-200/60 shadow-xs">
            <h3 class="text-[#0F294A] text-lg font-semibold mb-6">
                Job Fit Distribution
            </h3>
            <div class="relative w-full min-w-0 h-[400px]">
                <canvas id="kesesuaianChart"></canvas>
            </div>
        </div>

        <!-- Job Fit by Major Table -->
        <div class="w-full bg-white rounded-xl p-4 mb-10 border border-gray-200/60 shadow-xs">
            <!-- Header and Filter Button -->
            <div class="flex items-center justify-between gap-4">
                <h3 class="text-[#0F294A] text-lg font-medium">Job Fit Based on Major</h3>

                <!-- Filter Button -->
                <div class="relative mr-2">
                    <button id="sortButton" type="button" title="Filter and sort data"
                        aria-expanded="false" aria-haspopup="true"
                        class="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-gray-200 bg-white text-gray-600 text-sm font-medium hover:bg-blue-50 hover:text-[#1E3A8A] hover:border-blue-200 transition cursor-pointer">
                        <!-- Filter Icon -->
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round"
                                d="M12 3c2.755 0 5.455.232 8.083.678.533.09.917.556.917 1.096v1.044a2.25 2.25 0 0 1-.659 1.591l-5.432 5.432a2.25 2.25 0 0 0-.659 1.591v2.927a2.25 2.25 0 0 1-1.244 2.013L9.75 21v-6.568a2.25 2.25 0 0 0-.659-1.591L3.659 7.409A2.25 2.25 0 0 1 3 5.818V4.774c0-.54.384-1.006.917-1.096A48.32 48.32 0 0 1 12 3Z"/>
                        </svg>

                        <span class="mr-2">Filter</span>

                        <!-- Chevron Icon -->
                        <svg id="sortChevron" class="h-4 w-4 transition-transform duration-200"
                            fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7"/>
                        </svg>
                    </button>

                    <!-- Dropdown Menu -->
                    <div id="sortMenu" class="hidden absolute right-0 top-full mt-2 w-72 bg-white rounded-lg border border-gray-200 shadow-lg z-30 py-2">
                        <p class="px-4 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wide">
                            Sort by
                        </p>

                        <!-- Major A-Z -->
                        <button type="button" data-sort="prodi-asc"
                            class="sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="M20 8h-5"/><path d="M15 10V6.5a2.5 2.5 0 0 1 5 0V10"/><path d="M15 14h5l-5 6h5"/>
                            </svg>
                            <span class="ml-2">Alphabet (A - Z)</span>
                        </button>

                        <!-- Major Z-A -->
                        <button type="button" data-sort="prodi-desc"
                            class="sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 4v16"/><path d="M15 4h5l-5 6h5"/><path d="M15 20v-3.5a2.5 2.5 0 0 1 5 0V20"/><path d="M20 18h-5"/>
                            </svg>
                            <span class="ml-2">Alphabet (Z - A)</span>
                        </button>

                        <div class="border-t border-gray-100 my-1"></div>

                        <!-- Total Lowest-Highest -->
                        <button type="button" data-sort="jumlah-asc"
                            class="sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><rect x="15" y="4" width="4" height="6" ry="2"/><path d="M17 20v-6h-2"/><path d="M15 20h4"/>
                            </svg>
                            <span class="ml-2">Total Respondents (Lowest - Highest)</span>
                        </button>

                        <!-- Total Highest-Lowest -->
                        <button type="button" data-sort="jumlah-desc"
                            class="sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="M17 10V4h-2"/><path d="M15 10h4"/><rect x="15" y="14" width="4" height="6" ry="2"/>
                            </svg>
                            <span class="ml-2">Total Respondents (Highest - Lowest)</span>
                        </button>
                    </div>
                </div>
            </div>

            <p class="mt-1 mb-6 text-sm text-gray-500">Job fit based on major in table form</p>

            <!-- Table -->
            <div class="mb-2 ml-2 mr-2 overflow-x-auto rounded-lg border border-gray-200">
                <table class="min-w-full text-sm">
                    <thead class="bg-[#1E3A8A] text-left text-white">
                        <tr>
                            <th class="px-4 py-3">Major</th>
                            <th class="px-4 py-3 text-center">Matched</th>
                            <th class="px-4 py-3 text-center">Partially Matched</th>
                            <th class="px-4 py-3 text-center">Unmatched</th>
                        </tr>
                    </thead>

                    <tbody id="kesesuaianTbody" class="divide-y divide-gray-200">
                        @forelse ($kesesuaianProdi as $row)
                            @php
                                $jumlah =
                                    ($row['sesuai'] ?? 0) +
                                    ($row['sebagian sesuai'] ?? 0) +
                                    ($row['tidak sesuai'] ?? 0);
                            @endphp

                            <tr data-sortable data-prodi="{{ $row['prodi'] }}" data-jumlah="{{ $jumlah }}"
                                class="hover:bg-[#2B72D6]/5 transition">
                                <td class="px-4 py-3 font-medium text-[#0F294A]">
                                    {{ $row['prodi'] }}
                                </td>
                                <td class="px-4 py-3 text-center">
                                    {{ $row['sesuai'] ?? 0 }}
                                </td>
                                <td class="px-4 py-3 text-center">
                                    {{ $row['sebagian sesuai'] ?? 0 }}
                                </td>
                                <td class="px-4 py-3 text-center">
                                    {{ $row['tidak sesuai'] ?? 0 }}
                                </td>
                            </tr>
                        @empty
                            <tr>
                                <td colspan="4" class="px-4 py-6 text-center text-gray-500">
                                    No job fit data available for majors.
                                </td>
                            </tr>
                        @endforelse
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Filter and Sorting Script -->
        <script>
        document.addEventListener('DOMContentLoaded', function () {
            const sortButton = document.getElementById('sortButton');
            const sortMenu = document.getElementById('sortMenu');
            const sortChevron = document.getElementById('sortChevron');
            const tbody = document.getElementById('kesesuaianTbody');
            const sortOptions = document.querySelectorAll('.sort-option');

            if (!sortButton || !sortMenu || !tbody) return;

            function toggleDropdown(show) {
                sortMenu.classList.toggle('hidden', !show);
                sortButton.setAttribute('aria-expanded', show);
                sortChevron?.classList.toggle('rotate-180', show);
            }

            sortButton.addEventListener('click', function (event) {
                event.stopPropagation();
                const isOpen = !sortMenu.classList.contains('hidden');
                toggleDropdown(!isOpen);
            });

            document.addEventListener('click', function (event) {
                if (!sortButton.contains(event.target) && !sortMenu.contains(event.target)) {
                    toggleDropdown(false);
                }
            });

            document.addEventListener('keydown', function (event) {
                if (event.key === 'Escape') {
                    toggleDropdown(false);
                }
            });

            function sortRows(sortType) {
                const rows = Array.from(tbody.querySelectorAll('tr[data-sortable]'));

                rows.sort((a, b) => {
                    if (sortType.startsWith('prodi')) {
                        const prodiA = a.dataset.prodi;
                        const prodiB = b.dataset.prodi;

                        return sortType === 'prodi-asc'
                            ? prodiA.localeCompare(prodiB, 'en', { sensitivity: 'base', numeric: true })
                            : prodiB.localeCompare(prodiA, 'en', { sensitivity: 'base', numeric: true });
                    }

                    const jumlahA = Number(a.dataset.jumlah);
                    const jumlahB = Number(b.dataset.jumlah);

                    if (jumlahA === jumlahB) {
                        return a.dataset.prodi.localeCompare(b.dataset.prodi, 'en', { sensitivity: 'base', numeric: true });
                    }

                    return sortType === 'jumlah-asc'
                        ? jumlahA - jumlahB
                        : jumlahB - jumlahA;
                });

                rows.forEach(row => {
                    tbody.appendChild(row);
                });
            }

            sortOptions.forEach(button => {
                button.addEventListener('click', function () {
                    sortRows(this.dataset.sort);

                    sortOptions.forEach(option => {
                        option.classList.remove('bg-blue-50', 'text-[#1E3A8A]', 'font-semibold');
                        option.setAttribute('aria-pressed', 'false');
                    });

                    this.classList.add('bg-blue-50', 'text-[#1E3A8A]', 'font-semibold');
                    this.setAttribute('aria-pressed', 'true');
                    toggleDropdown(false);
                });
            });

            // Default: Major A-Z
            sortRows('prodi-asc');

            const defaultOption = document.querySelector('.sort-option[data-sort="prodi-asc"]');
            if (defaultOption) {
                defaultOption.classList.add('bg-blue-50', 'text-[#1E3A8A]', 'font-semibold');
                defaultOption.setAttribute('aria-pressed', 'true');
            }
        });
        </script>

        <!-- Charts Script -->
        <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1"></script>
        <script>
            const bidangLabels = @json($bidangLabels);
            const bidangJumlah = @json($bidangJumlah);

            const waktuLabels = @json($waktuLabels);
            const waktuJumlah = @json($waktuJumlah);

            const prodiLabels = @json($prodiLabels);
            const sesuaiData = @json($sesuaiData);
            const sebagianData = @json($sebagianData);
            const tidakData = @json($tidakData);

            // 1. Workfield Distribution
            new Chart(document.getElementById('bidangChart'), {
                type: 'bar',
                data: {
                    labels: bidangLabels,
                    datasets: [{
                        label: 'Total Respondent(s)',
                        data: bidangJumlah,
                        backgroundColor: '#2B72D6',
                        hoverBackgroundColor: '#1E3A8A',
                        borderRadius: 5,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: { precision: 0 },
                            title: { display: true, text: 'Total Respondent(s)' }
                        }
                    }
                }
            });

            // 2. Wait Time Distribution
            new Chart(document.getElementById('waktuChart'), {
                type: 'bar',
                data: {
                    labels: waktuLabels,
                    datasets: [{
                        label: 'Total Respondent(s)',
                        data: waktuJumlah,
                        backgroundColor: '#2B72D6',
                        hoverBackgroundColor: '#1E3A8A',
                        borderRadius: 5,
                        barThickness: 45,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: { precision: 0 },
                            title: { display: true, text: 'Total Respondent(s)' }
                        }
                    }
                }
            });

            // 3. Job Fit vs Major
            new Chart(document.getElementById('kesesuaianChart'), {
                type: 'bar',
                data: {
                    labels: prodiLabels,
                    datasets: [
                        {
                            label: 'Matched',
                            data: sesuaiData,
                            backgroundColor: '#2B72D6',
                        },
                        {
                            label: 'Partially Matched',
                            data: sebagianData,
                            backgroundColor: '#F59E0B',
                        },
                        {
                            label: 'Unmatched',
                            data: tidakData,
                            backgroundColor: '#e73841',
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    },
                    scales: {
                        x: { stacked: true },
                        y: {
                            stacked: true,
                            beginAtZero: true,
                            ticks: { precision: 0 },
                            title: { display: true, text: 'Total Respondent(s)' }
                        }
                    }
                }
            });
        </script>
    @endif
@endsection