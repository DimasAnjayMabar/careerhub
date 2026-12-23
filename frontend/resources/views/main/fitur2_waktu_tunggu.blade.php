@extends('base.fitur2')

@section('waktu-tunggu-content')
    @if ($error)
        <div class="text-red-500 text-center">{{ $error }}</div>
    @elseif (empty($detail))
        <div class="text-center text-gray-500">
            No data uploaded
        </div>
    @else
        <!-- Wait Time Chart -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-8 shadow-xs">
            <h3 class="text-[#0F294A] text-lg font-semibold">
                Skill Gap Based Wait Time
            </h3>

            <p class="mt-2 mb-6 text-sm text-gray-500">
                Comparison of the average time to find a first job based on the number of skill gaps
            </p>

            <div class="relative w-full min-w-0 h-[424px]">
                <canvas id="waktuTungguChart"></canvas>
            </div>
        </div>

        <!-- Chart.js -->
        <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1"></script>
        <script>
            const gapLabels = @json($gapLabels);
            const series = @json($series);
            const colors = ['#2B72D6', '#93C5FD', '#0F294A', '#F59E0B', '#10B981'];

            const datasets = series.map((item, index) => ({
                label: item.label,
                data: item.data,
                jumlahResponden: item.jumlahResponden,
                backgroundColor: colors[index % colors.length],
                hoverBackgroundColor: colors[index % colors.length],
                borderRadius: 6,
                maxBarThickness: 45
            }));

            new Chart(document.getElementById('waktuTungguChart'), {
                type: 'bar',
                data: { labels: gapLabels, datasets: datasets },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top',
                            align: 'end'
                        },
                        tooltip: {
                            callbacks: {
                                label: (ctx) => {
                                    const jumlah = ctx.dataset.jumlahResponden[ctx.dataIndex];
                                    return `Average of ${ctx.parsed.y} month(s) (respondents = ${jumlah})`;
                                }
                            }
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            title: {
                                display: true,
                                text: 'Average Wait Time (Months)'
                            }
                        },
                        x: {
                            title: {
                                display: true,
                                text: 'Total Skill Gap'
                            }
                        }
                    }
                }
            });
        </script>

        <!-- Wait Time Table -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-10 shadow-xs">
            <!-- Header and Filter Button -->
            <div class="flex items-center justify-between gap-4">
                <h3 class="text-[#0F294A] text-lg font-medium">
                    Skill Gap Based Wait Time
                </h3>

                <!-- Filter Button -->
                <div class="relative mr-2">
                    <button id="waktuSortButton" type="button" title="Filter and sort data"
                        aria-expanded="false" aria-haspopup="true"
                        class="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-gray-200 bg-white text-gray-600 text-sm font-medium hover:bg-blue-50 hover:text-[#1E3A8A] hover:border-blue-200 transition cursor-pointer">
                        <!-- Filter Icon -->
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round"
                                d="M12 3c2.755 0 5.455.232 8.083.678.533.09.917.556.917 1.096v1.044a2.25 2.25 0 0 1-.659 1.591l-5.432 5.432a2.25 2.25 0 0 0-.659 1.591v2.927a2.25 2.25 0 0 1-1.244 2.013L9.75 21v-6.568a2.25 2.25 0 0 0-.659-1.591L3.659 7.409A2.25 2.25 0 0 1 3 5.818V4.774c0-.54.384-1.006.917-1.096A48.32 48.32 0 0 1 12 3Z"/>
                        </svg>

                        <span class="mr-2">Filter</span>

                        <!-- Chevron Icon -->
                        <svg id="waktuSortChevron" class="h-4 w-4 transition-transform duration-200"
                            fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7"/>
                        </svg>
                    </button>

                    <!-- Dropdown Menu -->
                    <div id="waktuSortMenu" class="hidden absolute right-0 top-full mt-2 w-72 bg-white rounded-lg border border-gray-200 shadow-lg z-30 py-2">
                        <p class="px-4 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wide">
                            Sort by
                        </p>

                        <!-- Class Oldest-Newest -->
                        <button type="button" data-sort="angkatan-asc"
                            class="waktu-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><rect x="15" y="4" width="4" height="6" ry="2"/><path d="M17 20v-6h-2"/><path d="M15 20h4"/>
                            </svg>
                            <span class="ml-2">Class (Oldest - Newest)</span>
                        </button>

                        <!-- Class Newest-Oldest -->
                        <button type="button" data-sort="angkatan-desc"
                            class="waktu-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="M17 10V4h-2"/><path d="M15 10h4"/><rect x="15" y="14" width="4" height="6" ry="2"/>
                            </svg>
                            <span class="ml-2">Class (Newest - Oldest)</span>
                        </button>

                        <div class="border-t border-gray-100 my-1"></div>

                        <!-- Wait Time Shortest-Longest -->
                        <button type="button" data-sort="waktu-asc"
                            class="waktu-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><rect x="15" y="4" width="4" height="6" ry="2"/><path d="M17 20v-6h-2"/><path d="M15 20h4"/>
                            </svg>
                            <span class="ml-2">Wait Time (Shortest - Longest)</span>
                        </button>

                        <!-- Wait Time Longest-Shortest -->
                        <button type="button" data-sort="waktu-desc"
                            class="waktu-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="M17 10V4h-2"/><path d="M15 10h4"/><rect x="15" y="14" width="4" height="6" ry="2"/>
                            </svg>
                            <span class="ml-2">Wait Time (Longest - Shortest)</span>
                        </button>
                    </div>
                </div>
            </div>

            <p class="mt-1 mb-6 text-sm text-gray-500">
                Comparison of the average time to find a first job based on the number of skill gaps in table form
            </p>

            <!-- Table Content -->
            <div class="mb-2 ml-2 mr-2 overflow-x-auto rounded-lg border border-gray-200">
                <table class="min-w-full text-sm">
                    <thead class="bg-[#1E3A8A] text-left text-white">
                        <tr>
                            <th class="px-4 py-3 w-20 text-center">No</th>
                            <th class="px-4 py-3 text-center">Class</th>
                            <th class="px-4 py-3 text-center">Total Skill Gap</th>
                            <th class="px-4 py-3 text-center">Total Respondent(s)</th>
                            <th class="px-4 py-3 text-center">Average Wait Time (Months)</th>
                        </tr>
                    </thead>

                    <tbody id="waktuTungguTbody" class="divide-y divide-gray-200">
                        @foreach ($detail as $i => $row)
                            <tr data-sortable data-angkatan="{{ $row['angkatan'] }}" data-waktu="{{ $row['rata_waktu'] }}"
                                class="hover:bg-[#2B72D6]/5 transition">
                                <td class="row-number px-4 py-3 text-center text-gray-600">{{ $i + 1 }}</td>
                                <td class="px-4 py-3 text-center font-medium text-[#0F294A]">{{ $row['angkatan'] }}</td>
                                <td class="px-4 py-3 text-center">{{ $row['jumlah_gap'] }}</td>
                                <td class="px-4 py-3 text-center">{{ $row['jumlah_responden'] }}</td>
                                <td class="px-4 py-3 text-center">{{ number_format($row['rata_waktu'], 2) }}</td>
                            </tr>
                        @endforeach
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Filter and Sorting Script -->
        <script>
        document.addEventListener('DOMContentLoaded', function () {
            const sortButton = document.getElementById('waktuSortButton');
            const sortMenu = document.getElementById('waktuSortMenu');
            const sortChevron = document.getElementById('waktuSortChevron');
            const tbody = document.getElementById('waktuTungguTbody');
            const sortOptions = document.querySelectorAll('.waktu-sort-option');

            if (!sortButton || !sortMenu || !tbody) return;

            function toggleDropdown(show) {
                sortMenu.classList.toggle('hidden', !show);
                sortButton.setAttribute('aria-expanded', show);
                sortChevron?.classList.toggle('rotate-180', show);
            }

            sortButton.addEventListener('click', function (event) {
                event.stopPropagation();
                toggleDropdown(sortMenu.classList.contains('hidden'));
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
                    if (sortType.startsWith('angkatan')) {
                        const tahunA = Number(a.dataset.angkatan);
                        const tahunB = Number(b.dataset.angkatan);

                        return sortType === 'angkatan-asc'
                            ? tahunA - tahunB
                            : tahunB - tahunA;
                    }

                    const waktuA = Number(a.dataset.waktu);
                    const waktuB = Number(b.dataset.waktu);

                    if (waktuA === waktuB) {
                        return Number(a.dataset.angkatan) - Number(b.dataset.angkatan);
                    }

                    return sortType === 'waktu-asc' ? waktuA - waktuB : waktuB - waktuA;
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

            // Default: Class oldest to newest
            sortRows('angkatan-asc');

            const defaultOption = document.querySelector('.waktu-sort-option[data-sort="angkatan-asc"]');
            if (defaultOption) {
                defaultOption.classList.add('bg-blue-50', 'text-[#1E3A8A]', 'font-semibold');
                defaultOption.setAttribute('aria-pressed', 'true');
            }
        });
        </script>
    @endif
@endsection