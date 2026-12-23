@extends('base.fitur2')

@section('waktu-tunggu-content')

    @if ($error)
        <div class="text-red-500 text-center">
            {{ $error }}
        </div>

    @elseif (empty($detail))
        <div class="text-center text-gray-500">
            No data uploaded
        </div>

    @else

        <!-- Grafik -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-8 shadow-xs">

            <h3 class="text-[#0F294A] text-lg font-medium">
                Skill Gap Based Wait Time
            </h3>

            <p class="mt-2 mb-6 text-sm text-gray-500">
                Comparison of the average time to find a first job based on the number of skill gaps
            </p>

            <div class="relative w-full min-w-0 h-[424px]">
                <canvas id="waktuTungguChart"></canvas>
            </div>

        </div>

        <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1"></script>

        <script>
            const gapLabels = @json($gapLabels);
            const series = @json($series);

            const colors = [
                '#2B72D6',
                '#93C5FD',
                '#0F294A',
                '#F59E0B',
                '#10B981'
            ];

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

                data: {
                    labels: gapLabels,
                    datasets: datasets
                },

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
                                    const jumlah =
                                        ctx.dataset.jumlahResponden[ctx.dataIndex];

                                    return `Average of ${ctx.parsed.y} month (respondents = ${jumlah})`;
                                }
                            }
                        }
                    },

                    scales: {
                        y: {
                            beginAtZero: true,
                            title: {
                                display: true,
                                text: 'Wait Time (Month)'
                            }
                        },

                        x: {
                            title: {
                                display: true,
                                text: 'Total  Skill Gap'
                            }
                        }
                    }
                }
            });
        </script>

        <!-- Tabel -->
        <div class="w-full bg-white border border-gray-200/60 rounded-xl p-4 mb-10 shadow-xs">

            <h3 class="text-[#0F294A] text-lg font-medium">
                Skill Gap Based Wait Time
            </h3>

            <p class="mt-2 mb-6 text-sm text-gray-500">
                Comparison of the average time to find a first job based on the number of skill gaps in table
            </p>

            <div class="mb-2 ml-2 mr-2 overflow-x-auto rounded-lg border border-gray-200">

                <table class="min-w-full text-sm">

                    <thead class="bg-[#1E3A8A] text-left text-white">
                        <tr>
                            <th class="px-4 py-3 w-20 text-center">No</th>
                            <th class="px-4 py-3 text-center">Class</th>
                            <th class="px-4 py-3 text-center">Total Skill Gap</th>
                            <th class="px-4 py-3 text-center">Total Respondent(s)</th>
                            <th class="px-4 py-3 text-center">
                                Average Wait Time (Month)
                            </th>
                        </tr>
                    </thead>

                    <tbody class="divide-y divide-gray-200">

                        @foreach ($detail as $i => $row)
                            <tr class="hover:bg-[#2B72D6]/5 transition">

                                <td class="px-4 py-3 text-center text-gray-600">
                                    {{ $i + 1 }}
                                </td>

                                <td class="px-4 py-3 text-center font-medium text-[#0F294A]">
                                    {{ $row['angkatan'] }}
                                </td>

                                <td class="px-4 py-3 text-center">
                                    {{ $row['jumlah_gap'] }}
                                </td>

                                <td class="px-4 py-3 text-center">
                                    {{ $row['jumlah_responden'] }}
                                </td>

                                <td class="px-4 py-3 text-center">
                                    {{ number_format($row['rata_waktu'], 2) }}
                                </td>

                            </tr>
                        @endforeach

                    </tbody>

                </table>

            </div>
        </div>

    @endif

@endsection
