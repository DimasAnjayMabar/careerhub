@extends('base.fitur1')

@section('sertifikasi-content')
    <!-- State conditions -->
    @if ($error)
        <p class="text-red-500">{{ $error }}</p>
    @elseif (!$adaData)
        <p class="text-gray-500">No data uploaded</p>
    @else
        <!-- Chart data -->
        @php
            $batas = 15;
            $grafik = collect($data)->take($batas);
        @endphp

        <!-- Chart -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-8 shadow-xs">
            <h3 class="text-[#0F294A] text-lg font-semibold">Useful Certifications</h3>
            @if (count($data) > $batas)
                <p class="mt-2 mb-6 text-sm text-gray-500">
                    Only top {{ $batas }} certifications displayed in this graph
                </p>
            @else
                <p class="mt-2 mb-6 text-sm text-gray-500">
                    Only {{ count($data) }} certifications displayed in this graph
                </p>
            @endif

            <div class="relative w-full min-w-0 h-[424px]">
                <canvas id="chart"></canvas>
            </div>
        </div>

        <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1"></script>
        <script>
            const MAX_LABEL = 16;      // max characters for Y-axis labels
            const Y_AXIS_WIDTH = 120;  // fixed label area width (px)

            const semuaLabel = @json($grafik->pluck('sertifikasi')->values());

            new Chart(document.getElementById('chart'), {
                type: 'bar',
                data: {
                    labels: semuaLabel,
                    datasets: [{
                        label: 'Total',
                        data: @json($grafik->pluck('jumlah')->values()),
                        backgroundColor: '#2B72D6',
                        hoverBackgroundColor: '#1E3A8A',
                        borderRadius: 6,
                    }]
                },
                options: {
                    indexAxis: 'y',
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            callbacks: {
                                // Show full label text in tooltip
                                title: (items) => semuaLabel[items[0].dataIndex]
                            }
                        }
                    },
                    scales: {
                        x: {
                            beginAtZero: true,
                            ticks: { precision: 0 },
                            title: { display: true, text: 'Total Count(s)' }
                        },
                        y: {
                            // Lock label area width for consistent chart alignment
                            afterFit: (scale) => { scale.width = Y_AXIS_WIDTH; },
                            ticks: {
                                autoSkip: false,
                                callback: function (value) {
                                    const label = this.getLabelForValue(value);
                                    return label.length > MAX_LABEL
                                        ? label.slice(0, MAX_LABEL - 1) + '…'
                                        : label;
                                }
                            }
                        }
                    }
                }
            });
        </script>

        <!-- Certifications Table -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-10 shadow-xs">
            <!-- Header and Filter Button -->
            <div class="flex items-center justify-between gap-4">
                <h3 class="text-[#0F294A] text-lg font-medium">Useful Certifications</h3>

                <!-- Filter Button -->
                <div class="relative mr-2">
                    <button id="sertifikasiSortButton" type="button" title="Filter and sort data"
                        aria-expanded="false" aria-haspopup="true"
                        class="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-gray-200 bg-white text-gray-600 text-sm font-medium hover:bg-blue-50 hover:text-[#1E3A8A] hover:border-blue-200 transition cursor-pointer">
                        <!-- Filter Icon -->
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" d="M12 3c2.755 0 5.455.232 8.083.678.533.09.917.556.917 1.096v1.044a2.25 2.25 0 0 1-.659 1.591l-5.432 5.432a2.25 2.25 0 0 0-.659 1.591v2.927a2.25 2.25 0 0 1-1.244 2.013L9.75 21v-6.568a2.25 2.25 0 0 0-.659-1.591L3.659 7.409A2.25 2.25 0 0 1 3 5.818V4.774c0-.54.384-1.006.917-1.096A48.32 48.32 0 0 1 12 3Z" />
                        </svg>

                        <span class="mr-2">Filter</span>

                        <!-- Chevron Icon -->
                        <svg id="sertifikasiSortChevron" class="h-4 w-4 transition-transform duration-200" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
                        </svg>
                    </button>

                    <!-- Dropdown Menu -->
                    <div id="sertifikasiSortMenu" class="hidden absolute right-0 top-full mt-2 w-72 bg-white rounded-lg border border-gray-200 shadow-lg z-30 py-2">
                        <p class="px-4 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wide">
                            Sort by
                        </p>

                        <!-- Alphabet A-Z -->
                        <button type="button" data-sort="sertifikasi-asc"
                            class="sertifikasi-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="M20 8h-5"/><path d="M15 10V6.5a2.5 2.5 0 0 1 5 0V10"/><path d="M15 14h5l-5 6h5"/>
                            </svg>
                            <span class="ml-2">Alphabet (A - Z)</span>
                        </button>

                        <!-- Alphabet Z-A -->
                        <button type="button" data-sort="sertifikasi-desc"
                            class="sertifikasi-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 4v16"/><path d="M15 4h5l-5 6h5"/><path d="M15 20v-3.5a2.5 2.5 0 0 1 5 0V20"/><path d="M20 18h-5"/>
                            </svg>
                            <span class="ml-2">Alphabet (Z - A)</span>
                        </button>

                        <div class="border-t border-gray-100 my-1"></div>

                        <!-- Total Count Lowest-Highest -->
                        <button type="button" data-sort="jumlah-asc"
                            class="sertifikasi-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><rect x="15" y="4" width="4" height="6" ry="2"/><path d="M17 20v-6h-2"/><path d="M15 20h4"/>
                            </svg>
                            <span class="ml-2">Total Count(s) (Lowest - Highest)</span>
                        </button>

                        <!-- Total Count Highest-Lowest -->
                        <button type="button" data-sort="jumlah-desc"
                            class="sertifikasi-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="M17 10V4h-2"/><path d="M15 10h4"/><rect x="15" y="14" width="4" height="6" ry="2"/>
                            </svg>
                            <span class="ml-2">Total Count(s) (Highest - Lowest)</span>
                        </button>
                    </div>
                </div>
            </div>

            <p class="mt-1 mb-6 text-sm text-gray-500">All certifications displayed in this table</p>

            <div class="mb-2 ml-2 mr-2 overflow-x-auto rounded-lg border border-gray-200">
                <table class="min-w-full text-sm">
                    <thead class="bg-[#1E3A8A] text-left text-white text-md">
                        <tr>
                            <th class="px-4 py-3 w-24 text-center">No</th>
                            <th class="px-4 py-3">Certification</th>
                            <th class="px-4 py-3 w-48 text-center">Total Count(s)</th>
                        </tr>
                    </thead>

                    <tbody id="sertifikasiTbody" class="divide-y divide-gray-200">
                        @forelse ($data as $i => $row)
                            <tr
                                data-sortable
                                data-sertifikasi="{{ $row['sertifikasi'] }}"
                                data-jumlah="{{ $row['jumlah'] ?? 0 }}"
                                class="hover:bg-[#2B72D6]/5 transition"
                            >
                                <td class="row-number px-4 py-3 text-center text-gray-600">
                                    {{ $i + 1 }}
                                </td>

                                <td class="px-4 py-3 font-medium text-[#0F294A]">
                                    {{ $row['sertifikasi'] }}
                                </td>

                                <td class="px-4 py-3 text-center">
                                    {{ $row['jumlah'] ?? 0 }}
                                </td>
                            </tr>
                        @empty
                            <tr>
                                <td colspan="3" class="px-4 py-6 text-center text-gray-500">
                                    No certifications available for this workfield.
                                </td>
                            </tr>
                        @endforelse
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Certifications Filter and Sorting Script -->
        <script>
        document.addEventListener('DOMContentLoaded', function () {
            const sortButton = document.getElementById('sertifikasiSortButton');
            const sortMenu = document.getElementById('sertifikasiSortMenu');
            const sortChevron = document.getElementById('sertifikasiSortChevron');
            const tbody = document.getElementById('sertifikasiTbody');
            const sortOptions = document.querySelectorAll('.sertifikasi-sort-option');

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
                    if (sortType.startsWith('sertifikasi')) {
                        const sertifikasiA = a.dataset.sertifikasi;
                        const sertifikasiB = b.dataset.sertifikasi;

                        return sortType === 'sertifikasi-asc'
                            ? sertifikasiA.localeCompare(sertifikasiB, 'en', { sensitivity: 'base', numeric: true })
                            : sertifikasiB.localeCompare(sertifikasiA, 'en', { sensitivity: 'base', numeric: true });
                    }

                    const jumlahA = Number(a.dataset.jumlah);
                    const jumlahB = Number(b.dataset.jumlah);

                    if (jumlahA === jumlahB) {
                        return a.dataset.sertifikasi.localeCompare(b.dataset.sertifikasi, 'en', { sensitivity: 'base', numeric: true });
                    }

                    return sortType === 'jumlah-asc'
                        ? jumlahA - jumlahB
                        : jumlahB - jumlahA;
                });

                rows.forEach((row, index) => {
                    row.querySelector('.row-number').textContent = index + 1;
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

            // Default: Certification A-Z
            sortRows('sertifikasi-asc');

            const defaultOption = document.querySelector('.sertifikasi-sort-option[data-sort="sertifikasi-asc"]');
            if (defaultOption) {
                defaultOption.classList.add('bg-blue-50', 'text-[#1E3A8A]', 'font-semibold');
                defaultOption.setAttribute('aria-pressed', 'true');
            }
        });
        </script>
    @endif
@endsection