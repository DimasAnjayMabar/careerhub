
@extends('base.fitur2')

@section('waktu-tunggu-content')

    @if ($error)
        <div class="text-red-500 text-center">{{ $error }}</div>

    @elseif (empty($detail))
<<<<<<< HEAD
        <div class="text-center text-gray-500">
            No data uploaded
        </div>
=======
        <div class="text-center text-gray-500">Belum ada data Skill Gap dan Waktu Tunggu.</div>
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86

    @else

        <!-- Grafik -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-8 shadow-xs">
<<<<<<< HEAD

            <h3 class="text-[#0F294A] text-lg font-medium">
                Skill Gap Based Wait Time
            </h3>

=======
            <h3 class="text-[#0F294A] text-lg font-medium">Rata-Rata Waktu Tunggu Berdasarkan Skill Gap dan Angkatan</h3>
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86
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
<<<<<<< HEAD
                                    const jumlah =
                                        ctx.dataset.jumlahResponden[ctx.dataIndex];

                                    return `Average of ${ctx.parsed.y} month (respondents = ${jumlah})`;
=======
                                    const jumlah = ctx.dataset.jumlahResponden[ctx.dataIndex];
                                    return `Rata-rata ${ctx.parsed.y} bulan (responden = ${jumlah})`;
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86
                                }
                            }
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
<<<<<<< HEAD
                            title: {
                                display: true,
                                text: 'Wait Time (Month)'
                            }
=======
                            title: { display: true, text: 'Rata-rata Waktu Tunggu (Bulan)' }
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86
                        },
                        x: {
<<<<<<< HEAD
                            title: {
                                display: true,
                                text: 'Total  Skill Gap'
                            }
=======
                            title: { display: true, text: 'Jumlah Skill Gap' }
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86
                        }
                    }
                }
            });
        </script>

        <!-- Tabel Waktu Tunggu -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-10 shadow-xs">

<<<<<<< HEAD
            <h3 class="text-[#0F294A] text-lg font-medium">
                Skill Gap Based Wait Time
            </h3>
=======
            <!-- Header dan Tombol Filter -->
            <div class="flex items-center justify-between">
                <h3 class="text-[#0F294A] text-lg font-medium">
                    Rata-Rata Waktu Tunggu Berdasarkan Skill Gap dan Angkatan
                </h3>

                <div class="relative mr-2">
                    <button id="waktuSortButton" type="button" title="Filter dan urutkan data"
                        aria-expanded="false"
                        class="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-gray-200 bg-white text-gray-600 text-sm font-medium hover:bg-blue-50 hover:text-[#1E3A8A] hover:border-blue-200 transition cursor-pointer">

                        <!-- Icon Filter -->
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round"
                                d="M12 3c2.755 0 5.455.232 8.083.678.533.09.917.556.917 1.096v1.044a2.25 2.25 0 0 1-.659 1.591l-5.432 5.432a2.25 2.25 0 0 0-.659 1.591v2.927a2.25 2.25 0 0 1-1.244 2.013L9.75 21v-6.568a2.25 2.25 0 0 0-.659-1.591L3.659 7.409A2.25 2.25 0 0 1 3 5.818V4.774c0-.54.384-1.006.917-1.096A48.32 48.32 0 0 1 12 3Z"/>
                        </svg>

                        <span class="mr-2">Filter</span>

                        <!-- Chevron -->
                        <svg id="waktuSortChevron" class="h-4 w-4 transition-transform duration-200"
                            fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7"/>
                        </svg>
                    </button>

                    <!-- Dropdown Menu -->
                    <div id="waktuSortMenu" class="hidden absolute right-0 top-full mt-2 w-64 bg-white rounded-lg border border-gray-200 shadow-lg z-30 py-2">

                        <p class="px-4 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wide">
                            Urutkan berdasarkan
                        </p>

                        <!-- Angkatan Terlama-Terbaru -->
                        <button type="button" data-sort="angkatan-asc"
                            class="waktu-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">

                            <!-- Icon 0-1 -->
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/>
                                <path d="M7 20V4"/>
                                <rect x="15" y="4" width="4" height="6" ry="2"/>
                                <path d="M17 20v-6h-2"/>
                                <path d="M15 20h4"/>
                            </svg>

                            <span class="ml-2">Angkatan (Terlama - Terbaru)</span>
                        </button>

                        <!-- Angkatan Terbaru-Terlama -->
                        <button type="button" data-sort="angkatan-desc"
                            class="waktu-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">

                            <!-- Icon 1-0 -->
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/>
                                <path d="M7 20V4"/>
                                <path d="M17 10V4h-2"/>
                                <path d="M15 10h4"/>
                                <rect x="15" y="14" width="4" height="6" ry="2"/>
                            </svg>

                            <span class="ml-2">Angkatan (Terbaru - Terlama)</span>
                        </button>

                        <div class="border-t border-gray-100 my-1"></div>

                        <!-- Waktu Tunggu Terpendek-Terpanjang -->
                        <button type="button" data-sort="waktu-asc"
                            class="waktu-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">

                            <!-- Icon 0-1 -->
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/>
                                <path d="M7 20V4"/>
                                <rect x="15" y="4" width="4" height="6" ry="2"/>
                                <path d="M17 20v-6h-2"/>
                                <path d="M15 20h4"/>
                            </svg>

                            <span class="ml-2">Waktu Tunggu (Terpendek - Terpanjang)</span>
                        </button>

                        <!-- Waktu Tunggu Terpanjang-Terpendek -->
                        <button type="button" data-sort="waktu-desc"
                            class="waktu-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">

                            <!-- Icon 1-0 -->
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/>
                                <path d="M7 20V4"/>
                                <path d="M17 10V4h-2"/>
                                <path d="M15 10h4"/>
                                <rect x="15" y="14" width="4" height="6" ry="2"/>
                            </svg>

                            <span class="ml-2">Waktu Tunggu (Terpanjang - Terpendek)</span>
                        </button>
                    </div>
                </div>
            </div>
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86

            <p class="mt-2 mb-6 text-sm text-gray-500">
                Comparison of the average time to find a first job based on the number of skill gaps in table
            </p>

            <!-- Isi Tabel -->
            <div class="mb-2 ml-2 mr-2 overflow-x-auto rounded-lg border border-gray-200">
                <table class="min-w-full text-sm">
                    <thead class="bg-[#1E3A8A] text-left text-white">
                        <tr>
                            <th class="px-4 py-3 w-20 text-center">No</th>
<<<<<<< HEAD
                            <th class="px-4 py-3 text-center">Class</th>
                            <th class="px-4 py-3 text-center">Total Skill Gap</th>
                            <th class="px-4 py-3 text-center">Total Respondent(s)</th>
                            <th class="px-4 py-3 text-center">
                                Average Wait Time (Month)
                            </th>
=======
                            <th class="px-4 py-3 text-center">Angkatan</th>
                            <th class="px-4 py-3 text-center">Jumlah Skill Gap</th>
                            <th class="px-4 py-3 text-center">Jumlah Responden</th>
                            <th class="px-4 py-3 text-center">Rata-rata Waktu Tunggu (Bulan)</th>
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86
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

        <!-- JavaScript Filter dan Sorting -->
        <script>
        document.addEventListener('DOMContentLoaded', function () {
            const sortButton = document.getElementById('waktuSortButton');
            const sortMenu = document.getElementById('waktuSortMenu');
            const sortChevron = document.getElementById('waktuSortChevron');
            const tbody = document.getElementById('waktuTungguTbody');
            const sortOptions = document.querySelectorAll('.waktu-sort-option');

            if (!sortButton || !sortMenu || !tbody) return;

            // Buka dan tutup dropdown
            function toggleDropdown(show) {
                sortMenu.classList.toggle('hidden', !show);
                sortButton.setAttribute('aria-expanded', show);
                sortChevron.classList.toggle('rotate-180', show);
            }

            sortButton.addEventListener('click', function (event) {
                event.stopPropagation();
                toggleDropdown(sortMenu.classList.contains('hidden'));
            });

            // Tutup dropdown ketika klik di luar
            document.addEventListener('click', function (event) {
                if (!sortButton.contains(event.target) && !sortMenu.contains(event.target)) {
                    toggleDropdown(false);
                }
            });

            // Fungsi pengurutan tabel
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

            // Pilihan sorting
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

            // Default: Angkatan terlama ke terbaru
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
