@extends('base.fitur1')

@section('softskill-content')
    <!-- kondisi kondisi -->
    @if ($error)
        <p class="text-red-500">{{ $error }}</p>
    @elseif (!$adaData)
        <p class="text-gray-500">No data Uploaded</p>
    @else
        <!-- tampilan chart -->
        @php
            $batas  = 15;                                           
            $grafik = collect($data)->take($batas);
                   
        @endphp

        <!-- grafik -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-8 shadow-xs">
            <h3 class="text-[#0F294A] text-lg font-semibold">Soft Skill Required for Workfield(s)</h3>
            @if (count($data) > $batas)
                <p class="mt-2 mb-6 text-sm text-gray-500">
                    Only top {{ $batas }} soft skills displayed to this graph
                </p>
            @else
                <p class="mt-2 mb-6 text-sm text-gray-500">
                    Only {{ count ($data) }} soft skills displayed to this graph
                </p>
            @endif

            <div class="relative w-full min-w-0 h-[424px]">
                <canvas id="chart"></canvas>
            </div>
        </div>

        <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1"></script>
        <script>
            const MAX_LABEL = 16;      // batas karakter label sumbu Y
            const Y_AXIS_WIDTH = 112;  // lebar tetap area label (px)

            const semuaLabel = @json($grafik->pluck('skill')->values());

            new Chart(document.getElementById('chart'), {
                type: 'bar',
                data: {
                    labels: @json($grafik->pluck('skill')->values()),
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
                    plugins: { legend: { display: false } },

                    scales: {
                        x: {
                            beginAtZero: true,
                            ticks: { precision: 0 },
                            title: { display: true, text: 'Total Counts' }
                        },
                        y: {
                            // kunci lebar area label supaya posisi grafik konsisten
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


        <!--  -->
        <!-- Tabel -->
<<<<<<< HEAD
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-10 shadow-xs">
            <h3 class=" text-[#0F294A] text-lg font-medium">Soft Skills Required for Workfield(s)</h3>
            <p class="mt-2 mb-6 text-sm text-gray-500">All soft skills displayed to this table</p>
=======
         <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-10 shadow-xs">
            <!-- Header Judul dan Tombol Filter -->
            <div class="flex items-center justify-between">
                <h3 class="text-[#0F294A] text-lg font-medium">
                    Soft Skills yang Dibutuhkan Dunia Kerja
                </h3>

                <!-- Tombol Filter -->
                <div class="relative mr-2">
                    <button id="softSkillSortButton" type="button" title="Filter dan urutkan data"
                        class="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-gray-200 bg-white text-gray-600 text-sm font-medium
                            hover:bg-blue-50 hover:text-[#1E3A8A] hover:border-blue-200 transition cursor-pointer">

                        <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" d="M12 3c2.755 0 5.455.232 8.083.678.533.09.917.556.917 1.096v1.044a2.25 2.25 0 0 1-.659 1.591l-5.432 5.432a2.25 2.25 0 0 0-.659 1.591v2.927a2.25 2.25 0 0 1-1.244 2.013L9.75 21v-6.568a2.25 2.25 0 0 0-.659-1.591L3.659 7.409A2.25 2.25 0 0 1 3 5.818V4.774c0-.54.384-1.006.917-1.096A48.32 48.32 0 0 1 12 3Z" />
                        </svg>

                        <span class="mr-2">Filter</span>

                        <svg  id="iconArrow" class="h-4 w-4  transition-transform duration-200" fill="none" stroke="currentColor"stroke-width="2" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
                        </svg>

                    </button>


                    <!-- Dropdown Menu -->
                    <div id="softSkillSortMenu" class="hidden absolute right-0 top-full mt-2 w-64 bg-white rounded-lg border border-gray-200 shadow-lg z-30 py-2">

                        <p class="px-4 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wide">
                            Urutkan berdasarkan
                        </p>


                        <!-- Hard Skill A-Z -->
                        <button type="button" data-sort="skill-asc"
                            class="soft-skill-sort-option w-full flex items-center
                                gap-3 px-4 py-2.5 text-left text-sm
                                text-gray-700 hover:bg-blue-50
                                hover:text-[#1E3A8A] transition cursor-pointer">

                            <!-- Icon A-Z -->
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="M20 8h-5"/><path d="M15 10V6.5a2.5 2.5 0 0 1 5 0V10"/><path d="M15 14h5l-5 6h5"/>
                            </svg>

                            <span class="ml-2">Alfabet (A - Z)</span>

                        </button>


                        <!-- Hard Skill Z-A -->
                        <button type="button" data-sort="skill-desc"
                            class="soft-skill-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">

                            <!-- Icon Z-A -->
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-arrow-down-z-a preview-icon">
                                <path d="m3 16 4 4 4-4"/><path d="M7 4v16"/><path d="M15 4h5l-5 6h5"/><path d="M15 20v-3.5a2.5 2.5 0 0 1 5 0V20"/><path d="M20 18h-5"/>
                            </svg>

                            <span class="ml-2">Alfabet (Z - A)</span>

                        </button>


                        <!-- Divider -->
                        <div class="border-t border-gray-100 my-1"></div>


                        <!-- Jumlah Terkecil-Terbesar -->
                        <button type="button" data-sort="jumlah-asc"
                            class="soft-skill-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">

                            <!-- Icon 0-1 -->
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-arrow-down-0-1 preview-icon">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><rect x="15" y="4" width="4" height="6" ry="2"/><path d="M17 20v-6h-2"/><path d="M15 20h4"/>
                            </svg>

                            <span class="ml-2">Jumlah (Terkecil - Terbesar)</span>
                        </button>


                        <!-- Jumlah Terbesar-Terkecil -->
                        <button type="button" data-sort="jumlah-desc"
                            class="soft-skill-sort-option w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-blue-50 hover:text-[#1E3A8A] transition cursor-pointer">

                            <!-- Icon 1-0 -->
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-arrow-down-1-0 preview-icon">
                                <path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="M17 10V4h-2"/><path d="M15 10h4"/><rect x="15" y="14" width="4" height="6" ry="2"/>
                            </svg>

                            <span class="ml-2">Jumlah (Terbesar - Terkecil)</span>
                        </button>

                    </div>
                </div>
            </div>


            <p class="mt-1 mb-6 text-sm text-gray-500">
                Tabel daftar soft skills yang dibutuhkan dunia kerja
            </p>


            <!-- Tabel -->
            <div class="mb-2 ml-2 mr-2 overflow-x-auto rounded-lg border border-gray-200">
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86

                <table class="min-w-full text-sm">
                    <thead class="bg-[#1E3A8A] text-left text-white text-md">
                        <tr>
<<<<<<< HEAD
                            <th class="px-4 py-3 w-24 text-center">No</th>
                            <th class="px-4 py-3">Soft Skill</th>
                            <th class="px-4 py-3 w-48 text-center">Total Count(s)</th>
=======
                            <th class="px-4 py-3 w-24 text-center">
                                No
                            </th>

                            <th class="px-4 py-3">
                                Soft Skill
                            </th>

                            <th class="px-4 py-3 w-48 text-center">
                                Jumlah
                            </th>
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86
                        </tr>
                    </thead>


                    <tbody id="softSkillTbody" class="divide-y divide-gray-200">
                        @forelse ($data as $i => $row)

                            <tr
                                data-sortable
                                data-skill="{{ $row['skill'] }}"
                                data-jumlah="{{ $row['jumlah'] ?? 0 }}"
                                class="hover:bg-[#2B72D6]/5 transition"
                            >

                                <td class="row-number px-4 py-3 text-center text-gray-600">
                                    {{ $i + 1 }}
                                </td>

                                <td class="px-4 py-3 font-medium text-[#0F294A]">
                                    {{ $row['skill'] }}
                                </td>

                                <td class="px-4 py-3 text-center">
                                    {{ $row['jumlah'] ?? 0 }}
                                </td>

                            </tr>

                        @empty

                            <tr>
<<<<<<< HEAD
                                <td colspan="3" class="px-4 py-6 text-center text-gray-500">
                                    No uploaded data
=======
                                <td colspan="3"
                                    class="px-4 py-6 text-center text-gray-500">
                                    Belum ada skill untuk bidang ini.
>>>>>>> 0e0607547886f3a8e98d26a205a6c6028d3d2d86
                                </td>
                            </tr>

                        @endforelse
                    </tbody>
                </table>
            </div>
        </div>


        <!-- JavaScript Filter dan Sorting Soft Skills -->
        <script>
        document.addEventListener('DOMContentLoaded', function () {

            const sortButton = document.getElementById('softSkillSortButton');
            const sortMenu = document.getElementById('softSkillSortMenu');
            const sortChevron = document.getElementById('iconArrow');
            const tbody = document.getElementById('softSkillTbody');

            const sortOptions = document.querySelectorAll(
                '.soft-skill-sort-option'
            );

            if (!sortButton || !sortMenu || !tbody) return;


            // Membuka dan menutup dropdown
            function toggleDropdown(show) {

                sortMenu.classList.toggle('hidden', !show);

                sortButton.setAttribute('aria-expanded', show);

                sortChevron.classList.toggle('rotate-180', show);
            }


            // Klik tombol Filter
            sortButton.addEventListener('click', function (event) {

                event.stopPropagation();

                const isOpen = !sortMenu.classList.contains('hidden');

                toggleDropdown(!isOpen);
            });


            // Tutup dropdown ketika klik di luar
            document.addEventListener('click', function (event) {

                if (
                    !sortButton.contains(event.target) &&
                    !sortMenu.contains(event.target)
                ) {
                    toggleDropdown(false);
                }
            });


            // Tutup dropdown menggunakan Escape
            document.addEventListener('keydown', function (event) {

                if (event.key === 'Escape') {
                    toggleDropdown(false);
                }
            });


            // Fungsi pengurutan tabel
            function sortRows(sortType) {

                const rows = Array.from(
                    tbody.querySelectorAll('tr[data-sortable]')
                );

                rows.sort((a, b) => {

                    // Sorting berdasarkan nama soft skill
                    if (sortType.startsWith('skill')) {

                        const skillA = a.dataset.skill;
                        const skillB = b.dataset.skill;

                        return sortType === 'skill-asc'
                            ? skillA.localeCompare(skillB, 'id', {
                                sensitivity: 'base',
                                numeric: true
                            })
                            : skillB.localeCompare(skillA, 'id', {
                                sensitivity: 'base',
                                numeric: true
                            });
                    }


                    // Sorting berdasarkan jumlah
                    const jumlahA = Number(a.dataset.jumlah);
                    const jumlahB = Number(b.dataset.jumlah);

                    // Jika jumlah sama, urutkan berdasarkan skill A-Z
                    if (jumlahA === jumlahB) {

                        return a.dataset.skill.localeCompare(
                            b.dataset.skill,
                            'id',
                            { sensitivity: 'base', numeric: true }
                        );
                    }

                    return sortType === 'jumlah-asc'
                        ? jumlahA - jumlahB
                        : jumlahB - jumlahA;
                });


                // Tampilkan baris sesuai urutan baru
                rows.forEach((row, index) => {

                    // Perbarui nomor urut
                    row.querySelector('.row-number').textContent = index + 1;

                    // Pindahkan baris ke posisi baru
                    tbody.appendChild(row);
                });
            }


            // Event klik setiap pilihan sorting
            sortOptions.forEach(button => {

                button.addEventListener('click', function () {

                    const sortType = this.dataset.sort;

                    // Jalankan sorting
                    sortRows(sortType);


                    // Reset tampilan pilihan sebelumnya
                    sortOptions.forEach(option => {

                        option.classList.remove(
                            'bg-blue-50',
                            'text-[#1E3A8A]',
                            'font-semibold'
                        );

                        option.setAttribute('aria-pressed', 'false');
                    });


                    // Berikan highlight pada pilihan aktif
                    this.classList.add(
                        'bg-blue-50',
                        'text-[#1E3A8A]',
                        'font-semibold'
                    );

                    this.setAttribute('aria-pressed', 'true');


                    // Tutup dropdown
                    toggleDropdown(false);
                });
            });


            // DEFAULT: Soft Skill A-Z
            sortRows('skill-asc');


            // Tandai A-Z sebagai pilihan aktif
            const defaultOption = document.querySelector(
                '.soft-skill-sort-option[data-sort="skill-asc"]'
            );

            if (defaultOption) {

                defaultOption.classList.add(
                    'bg-blue-50',
                    'text-[#1E3A8A]',
                    'font-semibold'
                );

                defaultOption.setAttribute('aria-pressed', 'true');
            }

        });
        </script>

    @endif
@endsection