@extends('base.fitur1')

@section('hardskill-content')
    <!-- kondisi kondisi -->
    @if ($error)
        <p class="text-red-500">{{ $error }}</p>
    @elseif (!$adaData)
        <p class="text-gray-500">No data uploaded</p>
    @else
        <!-- tampilan chart -->
        @php
            $batas  = 15;                                           
            $grafik = collect($data)->take($batas);
                   
        @endphp

        <!-- grafik -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-8 shadow-xs">
            <h3 class="text-[#0F294A] text-lg font-semibold">Hard Skills Required for Workfield(s)</h3>
            @if (count($data) > $batas)
                <p class="mt-2 mb-6 text-sm text-gray-500">
                    Only top {{ $batas }} hard skills displayed to this graph
                </p>
            @else
                <p class="mt-2 mb-6 text-sm text-gray-500">
                    Only {{ count ($data) }} hard skills displayed to this graph
                </p>
            @endif

            <div class="relative w-full min-w-0 h-[424px]">
                <canvas id="chart"></canvas>
            </div>
        </div>

        <!-- <hr class="border-gray-200 mb-10"> -->

        <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1"></script>
        <script>
            const MAX_LABEL = 16;      // batas karakter label sumbu Y
            const Y_AXIS_WIDTH = 112;  // lebar tetap area label (px)

            const semuaLabel = @json($grafik->pluck('skill')->values());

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
                                // tooltip menampilkan teks lengkap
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
        <!-- Tabel Hard Skills yang Dibutuhkan Dunia Kerja -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-10 shadow-xs">
            <h3 class=" text-[#0F294A] text-lg font-medium">Hard Skills yang Dibutuhkan Dunia Kerja</h3>
            <p class="mt-2 mb-6 text-sm text-gray-500">Tabel daftar hard skills yang dibutuhkan dunia kerja</p>

            <div class="mb-2 ml-2 mr-2 overflow-x-auto rounded-lg border border-gray-200">

                <table class="min-w-full text-sm">
                    <thead class="bg-[#1E3A8A] text-left text-white text-md">
                        <tr>
                            <th class="px-4 py-3 w-24 text-center">No</th>
                            <th class="px-4 py-3">Hard Skill</th>
                            <th class="px-4 py-3 w-48 text-center">Jumlah</th>
                        </tr>
                    </thead>


                    <tbody id="hardSkillTbody" class="divide-y divide-gray-200">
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
                                <td colspan="3" class="px-4 py-6 text-center text-gray-500">
                                    Belum ada skill untuk bidang ini.
                                </td>
                            </tr>

                        @endforelse
                    </tbody>
                </table>
            </div>
        </div>


        <!-- JavaScript Filter dan Sorting Hard Skills -->
        <script>
        document.addEventListener('DOMContentLoaded', function () {

            const sortButton = document.getElementById('hardSkillSortButton');
            const sortMenu = document.getElementById('hardSkillSortMenu');
            const sortChevron = document.getElementById('iconArrow');
            const tbody = document.getElementById('hardSkillTbody');

            const sortOptions = document.querySelectorAll(
                '.hard-skill-sort-option'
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

                    // Sorting berdasarkan nama hard skill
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


            // DEFAULT: Hard Skill A-Z
            sortRows('skill-asc');


            // Tandai A-Z sebagai pilihan aktif
            const defaultOption = document.querySelector(
                '.hard-skill-sort-option[data-sort="skill-asc"]'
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