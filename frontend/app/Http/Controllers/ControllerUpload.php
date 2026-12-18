<?php

namespace App\Http\Controllers;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Http\UploadedFile;
use Illuminate\Pagination\LengthAwarePaginator;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Http;

class ControllerUpload extends Controller
{
    private const PREVIEW_LIMIT = 8;
    private const PER_PAGE = 10;
    private const CACHE_KEY = 'master_data.current_file';

    public function index(Request $request)
    {
        $file = $this->getCurrentFile();
        $showAll = $request->query('tampil') === 'semua';

        $rows = [];
        $total = 0;
        $paginator = null;

        if ($file) {
            $page = max(1, (int) $request->query('page', 1));

            $perPage = $showAll
                ? self::PER_PAGE
                : self::PREVIEW_LIMIT;

            $result = $this->getRows(
                $showAll ? $page : 1,
                $perPage
            );

            $rows = $result['data'];
            $total = $result['total'];

            if ($showAll) {
                $paginator = new LengthAwarePaginator(
                    $rows,
                    $total,
                    self::PER_PAGE,
                    $page,
                    [
                        'path' => $request->url(),
                        'query' => ['tampil' => 'semua'],
                    ]
                );
            }
        }

        return view('base.upload', [
            'file' => $file,
            'rows' => $rows,
            'total' => $total,
            'showAll' => $showAll,
            'paginator' => $paginator,
            'previewLimit' => self::PREVIEW_LIMIT,
        ]);
    }

    // Upload Excel (mendukung 1 atau banyak file)
    public function upload(Request $request): RedirectResponse
    {
        $useLegacyKey = $request->hasFile('file') && !$request->hasFile('files');

        if ($useLegacyKey) {
            $raw = $request->file('file');
            $request->validate(
                is_array($raw)
                    ? [
                        'file' => ['required', 'array', 'min:1'],
                        'file.*' => ['required', 'file', 'mimes:xlsx,xls', 'max:10240'],
                    ]
                    : [
                        'file' => ['required', 'file', 'mimes:xlsx,xls', 'max:10240'],
                    ],
                [
                    'file.required' => 'Pilih file Excel terlebih dahulu.',
                    'file.mimes' => 'Format file harus .xlsx atau .xls.',
                    'file.max' => 'Ukuran file maksimal 10 MB.',
                    'file.uploaded' => 'File gagal diunggah. Coba lagi.',
                    'file.*.mimes' => 'Semua file harus berformat .xlsx atau .xls.',
                    'file.*.max' => 'Ukuran masing-masing file maksimal 10 MB.',
                    'file.*.uploaded' => 'Salah satu file gagal diunggah. Coba lagi.',
                ]
            );
            $uploadedFiles = array_values(is_array($raw) ? $raw : [$raw]);
        } else {
            $request->validate(
                [
                    'files' => ['required', 'array', 'min:1'],
                    'files.*' => ['required', 'file', 'mimes:xlsx,xls', 'max:10240'],
                ],
                [
                    'files.required' => 'Pilih minimal satu file Excel terlebih dahulu.',
                    'files.array' => 'Format unggahan tidak valid.',
                    'files.min' => 'Pilih minimal satu file Excel terlebih dahulu.',
                    'files.*.required' => 'Salah satu file tidak valid.',
                    'files.*.file' => 'Salah satu file gagal diunggah.',
                    'files.*.mimes' => 'Semua file harus berformat .xlsx atau .xls.',
                    'files.*.max' => 'Ukuran masing-masing file maksimal 10 MB.',
                    'files.*.uploaded' => 'Salah satu file gagal diunggah. Coba lagi.',
                ]
            );
            $uploadedFiles = array_values($request->file('files'));
        }

        try {
            $summary = $this->sendToBackend($uploadedFiles);

        } catch (ConnectionException $e) {
            report($e);

            return back()->withErrors([
                'file' => 'Tidak bisa terhubung ke server data. Coba lagi beberapa saat.',
            ]);

        } catch (\Throwable $e) {
            report($e);

            return back()->withErrors([
                'file' => $e->getMessage(),
            ]);
        }

        $filenames = array_map(
            fn (UploadedFile $f) => $f->getClientOriginalName(),
            $uploadedFiles
        );

        // Simpan informasi file aktif
        Cache::forever(self::CACHE_KEY, [
            'filename' => count($filenames) === 1
                ? $filenames[0]
                : implode(', ', $filenames),
            'filenames' => $filenames,
            'file_count' => count($filenames),
            'uploaded_at' => now()->toDateTimeString(),
            'total_rows' => $summary['jumlah_diproses'] ?? 0,
        ]);

        $count = count($uploadedFiles);
        $message = $count === 1
            ? 'File berhasil diunggah dan menggantikan data sebelumnya.'
            : "{$count} file berhasil diunggah dan menggantikan data sebelumnya.";

        return redirect()
            ->route('base.upload.index')
            ->with('success', $message)
            ->with('upload_summary', $summary);
    }

   
    // Hapus data
    public function destroy(): RedirectResponse
    {
        try {
            Http::timeout(30)
                ->delete($this->backendUrl('responden'))
                ->throw();

        } catch (ConnectionException $e) {
            report($e);

            return back()->withErrors([
                'file' => 'Tidak bisa terhubung ke server data.',
            ]);

        } catch (\Throwable $e) {
            report($e);

            return back()->withErrors([
                'file' => 'Gagal menghapus data responden.',
            ]);
        }

        // Hapus informasi file aktif
        Cache::forget(self::CACHE_KEY);

        return redirect()
            ->route('base.upload.index')
            ->with('success', 'Data berhasil dihapus.');
    }


    // Ambil informasi file aktif
    private function getCurrentFile(): ?array
    {
        return Cache::get(self::CACHE_KEY);
    }


    // Ambil data responden
    /**
     * @return array{data: array<int, array>, total: int}
     */
    private function getRows(int $page, int $perPage): array
    {
        $response = Http::timeout(30)
            ->get($this->backendUrl('responden'), [
                'page' => $page,
                'limit' => $perPage,
            ])
            ->throw()
            ->json();

        return [
            'data' => $response['data'] ?? [],
            'total' => $response['total'] ?? 0,
        ];
    }

    /**
     * @param  array<int, UploadedFile>  $files
     */
    private function sendToBackend(array $files): array
    {
        $request = Http::timeout(120);

        foreach ($files as $file) {
            $request = $request->attach(
                'files',
                file_get_contents($file->getRealPath()),
                $file->getClientOriginalName()
            );
        }

        $response = $request->post($this->backendUrl('ingest'));

        if ($response->failed()) {
            $detail = $response->json('detail');

            throw new \RuntimeException(
                is_string($detail)
                    ? $detail
                    : 'Server menolak file. Periksa isi dan format kolomnya.'
            );
        }

        $data = $response->json();

        if (!($data['ok'] ?? false)) {
            throw new \RuntimeException(
                $data['error'] ?? 'Gagal memproses file Excel.'
            );
        }

        return $data['summary'] ?? $data;
    }


    // HELPER URL FASTAPI
    private function backendUrl(string $endpoint): string
    {
        return rtrim(
            (string) config('services.python.url'),
            '/'
        ) . '/' . ltrim($endpoint, '/');
    }
}
