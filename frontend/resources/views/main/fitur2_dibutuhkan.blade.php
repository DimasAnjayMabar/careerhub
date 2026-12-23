
@extends('base.fitur2')

@section('dibutuhkan-content')

    @if ($error)
        <div class="text-red-500 text-center">
            {{ $error }}
        </div>

    @elseif (empty($banding))
        <div class="text-center text-gray-500">
            No uploaded data
        </div>

    @else

        @php
            $batas = 15;
            $grafik = collect($banding)->take($batas);
            $skill = $grafik->pluck('skill')->values();
            $dibutuhkan = $grafik->pluck('dibutuhkan')->values();
            $tidakDisebut = $grafik->pluck('dirasa_kurang')->values();
        @endphp

        <!-- Grafik Perbandingan Skill -->
        <div class="w-full bg-white border border-gray-200/60 shadow-xs rounded-xl p-4 mb-8">
<<<<<<< HEAD
            <h3 class="text-[#0F294A] text-lg font-semibold">Comparison Between Required and Non-required Skills</h3>
            <p class="mt-2 mb-6 text-sm text-gray-500">
                Comparison displayed in graph
            </p>
=======
            <h3 class="text-[#0F294A] text-lg font-semibold">Perbandingan Skill yang Dibutuhkan dan Tidak Disebut</h3>
            <p class="mt-2 mb-6 text-sm text-gray-500">Perbandingan skill yang dibutuhkan dan tidak disebut oleh alumni</p>
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86

            <div class="relative w-full min-w-0 h-[424px] mt-8">
                <canvas id="dibutuhkanChart"></canvas>
            </div>
        </div>

        <!-- Chart.js -->
        <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1"></script>
        <script>
            const MAX_LABEL = 16;
            const Y_AXIS_WIDTH = 112;

            const skill = @json($skill);
            const dibutuhkan = @json($dibutuhkan);
            const tidakDisebut = @json($tidakDisebut);

            new Chart(document.getElementById('dibutuhkanChart'), {
                type: 'bar',
                data: {
                    labels: skill,
                    datasets: [
                        {
                            label: 'Required Mention',
                            data: dibutuhkan,
                            backgroundColor: '#2B72D6',
                            hoverBackgroundColor: '#1E3A8A',
                            borderRadius: 6,
                        },
                        {
                            label: 'Non-required Mention',
                            data: tidakDisebut,
                            backgroundColor: '#F59E0B',
                            hoverBackgroundColor: '#D97706',
                            borderRadius: 6,
                        }
                    ]
                },
                options: {
                    indexAxis: 'y',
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
                                title: (items) => skill[items[0].dataIndex]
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

<<<<<<< HEAD
        <!--  -->
        <!--  Tabel -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-10 shadow-xs">
            <h3 class=" text-[#0F294A] text-lg font-medium">Comparison Between Required and Non-required Skills</h3>
            <p class="mt-2 mb-6 text-sm text-gray-500">Comparison in table form</p>
=======
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86

        <!-- Tabel Perbandingan Skill -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-10 shadow-xs">

            <!-- Header dan Tombol Filter -->
            <div class="flex items-center justify-between">
                <h3 class="text-[#0F294A] text-lg font-medium">Perbandingan Skill yang Dibutuhkan dan Tidak Disebut</h3>

                <div class="relative mr-2">
                    <button id="dibutuhkanSortButton" type="button" title="Filter dan urutkan data"
                        aria-expanded="false"
                        class="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-gray-200 bg-white text-gray-600 text-sm font-medium hover:bg-blue-50 hover:text-[#1E3A8A] hover:border-blue-200 transition cursor-pointer">

                        <!-- Icon Filter -->
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round"
                                d="M12 3c2.755 0 5.455.232 8.083.678.533.09.917.556.917 1.096v1.044a2.25 2.25 0 0 1-.659 1.591l-5.432 5.432a2.25 2.25 0 0 0-.659 1.591v2.927a2.25 2.25 0 0 1-1.244 2.013L9.75 21v-6.568a2.25 2.25 0 0 0-.659-1.591L3.659 7.409A2.25 2.25 0 0 1 3 5.818V4.774c0-.54.384-1.006.917-1.096A48.32 48.32 0 0 1 12 3Z"/>
                        </svg>

                        <span class="mr-2">Filter</span>

                        <!-- Chevron -->
                        <svg id="dibutuhkanSortChevron" class="h-4 w-4 transition-transform duration-200"
                            fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7"/>
                        </svg>
                    </button>

                    <!-- Dropdown Menu -->
                    <div id="dibutuhkanSortMenu" class="hidden absolute right-0 top-full mt-2 w-64 bg-white rounded-lg border border-gray-200 shadow-lg z-30 py-2">

                        <p class="px-4 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wide">
                            Urutkan berdasarkan
                        </p>

                        <!-- Skill A-Z -->
                        <button type="button" data-sort="skill-asc"
                            class="dibutuhkan-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="M20 8h-5"/><path d="M15 10V6.5a2.5 2.5 0 0 1 5 0V10"/><path d="M15 14h5l-5 6h5"/>
                            </svg>
                            <span class="ml-2">Alfabet (A - Z)</span>
                        </button>

                        <!-- Skill Z-A -->
                        <button type="button" data-sort="skill-desc"
                            class="dibutuhkan-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 4v16"/><path d="M15 4h5l-5 6h5"/><path d="M15 20v-3.5a2.5 2.5 0 0 1 5 0V20"/><path d="M20 18h-5"/>
                            </svg>
                            <span class="ml-2">Alfabet (Z - A)</span>
                        </button>

                        <div class="border-t border-gray-100 my-1"></div>

                        <!-- Tidak Disebut Terkecil-Terbesar -->
                        <button type="button" data-sort="jumlah-asc"
                            class="dibutuhkan-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><rect x="15" y="4" width="4" height="6" ry="2"/><path d="M17 20v-6h-2"/><path d="M15 20h4"/>
                            </svg>
                            <span class="ml-2">Tidak Disebut (Terkecil - Terbesar)</span>
                        </button>

                        <!-- Tidak Disebut Terbesar-Terkecil -->
                        <button type="button" data-sort="jumlah-desc"
                            class="dibutuhkan-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="M17 10V4h-2"/><path d="M15 10h4"/><rect x="15" y="14" width="4" height="6" ry="2"/>
                            </svg>
                            <span class="ml-2">Tidak Disebut (Terbesar - Terkecil)</span>
                        </button>
                    </div>
                </div>
            </div>

            <p class="mt-1 mb-6 text-sm text-gray-500">Tabel perbandingan skill yang dibutuhkan namun tidak disebut</p>

            <!-- Isi Tabel -->
            <div class="mb-2 mr-2 ml-2 overflow-x-auto rounded-lg border border-gray-200">
                <table class="min-w-full text-sm">
                    <thead class="bg-[#1E3A8A] text-left text-white text-md">
                        <tr>
                            <th class="px-4 py-3 w-24 text-center">No</th>
                            <th class="px-4 py-3">Skill</th>
                            <th class="px-4 py-3 text-center">Required Mention</th>
                            <th class="px-4 py-3 text-center">Non-required Mention</th>
                        </tr>
                    </thead>

                    <tbody id="dibutuhkanTbody" class="divide-y divide-gray-200">
                        @forelse ($banding as $i => $row)
                            <tr data-sortable data-skill="{{ $row['skill'] }}" data-dibutuhkan="{{ $row['dibutuhkan'] }}" data-tidak-disebut="{{ $row['dirasa_kurang'] }}"
                                class="hover:bg-[#2B72D6]/5 transition">

                                <td class="row-number px-4 py-3 text-center text-gray-600">{{ $i + 1 }}</td>
                                <td class="px-4 py-3 font-medium text-[#0F294A]">{{ $row['skill'] }}</td>
                                <td class="px-4 py-3 text-center">{{ $row['dibutuhkan'] }}</td>
                                <td class="px-4 py-3 text-center">{{ $row['dirasa_kurang'] }}</td>
                            </tr>
                        @empty
                            <tr>
                                <td colspan="4" class="px-4 py-6 text-center text-gray-500">
                                    Belum ada data perbandingan skill.
                                </td>
                            </tr>
                        @endforelse
                    </tbody>
                </table>
            </div>
        </div>


        <!-- JavaScript Filter dan Sorting -->
        <script>
        document.addEventListener('DOMContentLoaded', function () {
            const sortButton = document.getElementById('dibutuhkanSortButton');
            const sortMenu = document.getElementById('dibutuhkanSortMenu');
            const sortChevron = document.getElementById('dibutuhkanSortChevron');
            const tbody = document.getElementById('dibutuhkanTbody');
            const sortOptions = document.querySelectorAll('.dibutuhkan-sort-option');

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

            // Tutup saat klik di luar dropdown
            document.addEventListener('click', function (event) {
                if (!sortButton.contains(event.target) && !sortMenu.contains(event.target)) {
                    toggleDropdown(false);
                }
            });

            // Fungsi pengurutan tabel
            function sortRows(sortType) {
                const rows = Array.from(tbody.querySelectorAll('tr[data-sortable]'));

                rows.sort((a, b) => {
                    if (sortType.startsWith('skill')) {
                        const skillA = a.dataset.skill;
                        const skillB = b.dataset.skill;

                        return sortType === 'skill-asc'
                            ? skillA.localeCompare(skillB, 'id', { sensitivity: 'base', numeric: true })
                            : skillB.localeCompare(skillA, 'id', { sensitivity: 'base', numeric: true });
                    }

                    const jumlahA = Number(a.dataset.tidakDisebut);
                    const jumlahB = Number(b.dataset.tidakDisebut);

                    // Jika jumlah Tidak Disebut sama, urutkan Skill A-Z
                    if (jumlahA === jumlahB) {
                        return a.dataset.skill.localeCompare(b.dataset.skill, 'id', { sensitivity: 'base', numeric: true });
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

            // Default: Skill A-Z
            sortRows('skill-asc');

            const defaultOption = document.querySelector('.dibutuhkan-sort-option[data-sort="skill-asc"]');

            if (defaultOption) {
                defaultOption.classList.add('bg-blue-50', 'text-[#1E3A8A]', 'font-semibold');
                defaultOption.setAttribute('aria-pressed', 'true');
            }
        });
        </script>

    @endif

@endsection
