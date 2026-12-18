<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\ControllerFitur1;
use App\Http\Controllers\ControllerFitur2;
use App\Http\Controllers\ControllerFitur3;
use App\Http\Controllers\ControllerFitur4;
use App\Http\Controllers\ControllerUpload;

// Fitur 1
Route::get('/tracer-study/hard-skill', [ControllerFitur1::class, 'hardSkills']);
Route::get('/tracer-study/soft-skill', [ControllerFitur1::class, 'softSkills']);
Route::get('/tracer-study/sertifikasi', [ControllerFitur1::class, 'sertifikasi']);
Route::get('/tracer-study/matriks', [ControllerFitur1::class, 'matriks']);

// Fitur 2
Route::get('/tracer-study/skill-gap', [ControllerFitur2::class, 'skillGap']);
Route::get('/tracer-study/dibutuhkan-tidak-disebut', [ControllerFitur2::class, 'dibutuhkanVsTidakDisebut']);
Route::get('/tracer-study/tren-skill', [ControllerFitur2::class, 'tren']);
Route::get('/tracer-study/waktu-tunggu', [ControllerFitur2::class, 'waktuTunggu']);

// Fitur 3
Route::get('/', [ControllerFitur3::class, 'dashboard']);

// Fitur 4
Route::get('/tracer-study-career-navigation/{tab?}', [ControllerFitur4::class, 'careerNavigation'])->where('tab', 'matcher');;
Route::post('/tracer-study-career-navigation/match', [ControllerFitur4::class, 'match']);

// Upload
Route::get('/tracer-study/master-data', [ControllerUpload::class, 'index'])->name('base.upload.index');
Route::post('/master-data/upload', [ControllerUpload::class, 'upload'])->name('base.upload');
Route::delete('/master-data', [ControllerUpload::class, 'destroy'])->name('base.upload.destroy');

