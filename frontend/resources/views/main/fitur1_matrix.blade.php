@extends('base.fitur1')

@section('matrix-content')
    @if (!empty($error))
        <p class="text-red-500">{{ $error }}</p>
    @elseif (empty($adaData) || empty($matrix))
        <p class="text-gray-500">Belum ada data. Silakan upload Excel terlebih dahulu.</p>
    @else
        @php
            $prodiList = array_keys($matrix);

            // gabungkan bidangList + kunci bidang di matrix (mis. "Tidak diketahui")
            // supaya total tabel selalu akurat tanpa mengubah dropdown tab lain
            $bidangDiMatrix = collect($matrix)
                ->flatMap(fn ($row) => is_array($row) ? array_keys($row) : [])
                ->unique();
            $semuaBidangMatrix = collect($bidangList)
                ->merge($bidangDiMatrix)
                ->unique()
                ->values();

            // satu baris per bidang, buang bidang yang tidak punya alumni, urutkan dari terbanyak
            $baris = $semuaBidangMatrix
                ->map(function ($b) use ($matrix, $prodiList) {
                    $sel = [];
                    foreach ($prodiList as $p) {
                        $sel[$p] = $matrix[$p][$b] ?? 0;
                    }
                    return ['bidang' => $b, 'sel' => $sel, 'total' => array_sum($sel)];
                })
                ->filter(fn ($r) => $r['total'] > 0)
                ->sortByDesc('total')
                ->values();

            $totalKolom = [];
            foreach ($prodiList as $p) {
                $totalKolom[$p] = $baris->sum(fn ($r) => $r['sel'][$p]);
            }

            $totalMatrix = array_sum($totalKolom);
            $adaKesesuaian = is_array($kesesuaian ?? null)
                && array_key_exists('true', $kesesuaian)
                && array_key_exists('false', $kesesuaian);
            $kTrue = $adaKesesuaian ? (int) $kesesuaian['true'] : 0;
            $kFalse = $adaKesesuaian ? (int) $kesesuaian['false'] : 0;
            $dikecualikan = $adaKesesuaian ? max(0, $totalMatrix - ($kTrue + $kFalse)) : 0;
        @endphp

        <!-- Informasi -->
        <div class="bg-white border border-gray-200/60 p-4 rounded-xl mb-10 shadow-xs">
            <p class="text-sm font-medium text-gray-800 ml-2">Informasi</p>
            <div class="flex mt-2 ml-2 gap-10">
                <p class="text-xs text-gray-600">
                    Baris = Bidang pekerjaan</p>
                <span class="text-xs text-gray-600 ml-2">
                    Kolom = Prodi</span>
            </div>
            <p class="mt-2 text-xs text-gray-600 ml-2">
                Angka = Jumlah alumni dari prodi tersebut yang bekerja di bidang itu</p>

            @if ($adaKesesuaian)
                <div class="mt-4 ml-2 flex flex-wrap items-center gap-x-6 gap-y-1 text-sm font-semibold">
                    <span class="text-green-700">True = {{ number_format($kTrue) }}</span>
                    <span class="text-red-600">False = {{ number_format($kFalse) }}</span>
                    @if ($dikecualikan > 0)
                        <span class="text-xs font-normal text-gray-500">
                            (Dikecualikan: {{ number_format($dikecualikan) }})
                        </span>
                    @endif
                </div>
                <p class="mt-1.5 ml-2 mb-6 text-xs text-gray-500">
                    Bidang pekerjaan cocok dengan prodi = True. Tidak cocok = False
                </p>
            @else
                <p class="mt-3 ml-2 mb-6 text-xs text-amber-600">
                    Data kesesuaian belum dikirim oleh backend.
                </p>
            @endif

            <!-- tabel -->
            <div class="overflow-x-auto rounded-lg bg-white border border-gray-200 mb-2 mr-2 ml-2 shadow-xs">
                <table class="min-w-full text-sm">
                    <thead class="bg-[#1E3A8A] text-white">
                        <tr>
                            <th class="px-4 py-3 text-left font-semibold sticky left-0 z-10 bg-[#1E3A8A]">Bidang Pekerjaan</th>
                            @foreach ($prodiList as $p)
                                <th class="px-4 py-3 text-center font-semibold whitespace-nowrap">{{ $p }}</th>
                            @endforeach
                            <th class="px-4 py-3 text-center font-semibold sticky right-0 z-10 bg-[#162d6b] border-l border-white/20">Total</th>
                        </tr>
                    </thead>

                    <tbody class="divide-y divide-gray-100">
                        @foreach ($baris as $r)
                            <tr class="hover:bg-[#2B72D6]/5 transition">
                                <td class="px-4 py-3 font-medium text-[#0F294A] sticky left-0 z-10 bg-white whitespace-nowrap">
                                    {{ $r['bidang'] }}
                                </td>

                                @foreach ($prodiList as $p)
                                    @php $v = $r['sel'][$p]; @endphp
                                    @if ($v > 0)
                                        <td class="px-4 py-3 text-center font-semibold bg-[#2B72D6]/10 text-[#1E3A8A]">{{ $v }}</td>
                                    @else
                                        <td class="px-4 py-3 text-center text-gray-300">–</td>
                                    @endif
                                @endforeach

                                <td class="px-4 py-3 text-center font-bold text-[#1E3A8A] sticky right-0 z-10 bg-gray-50 border-l border-gray-200">
                                    {{ $r['total'] }}
                                </td>
                            </tr>
                        @endforeach
                    </tbody>

                    <tfoot class="bg-gray-100 font-bold text-[#0F294A]">
                        <tr>
                            <td class="px-4 py-3 sticky left-0 z-10 bg-gray-100">Total</td>
                            @foreach ($prodiList as $p)
                                <td class="px-4 py-3 text-center">{{ $totalKolom[$p] }}</td>
                            @endforeach
                            <td class="px-4 py-3 text-center text-[#1E3A8A] sticky right-0 z-10 bg-gray-100 border-l border-gray-200">
                                {{ $totalMatrix }}
                            </td>
                        </tr>
                    </tfoot>
                </table>
            </div>
        </div>
    @endif
@endsection