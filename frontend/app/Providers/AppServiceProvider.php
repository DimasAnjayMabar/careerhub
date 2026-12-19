<?php

namespace App\Providers;

use Illuminate\Support\ServiceProvider;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\URL;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        //
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Http::globalOptions([
            'connect_timeout' => 120,
            'timeout'         => 240,
        ]);

        if (!app()->runningInConsole()) {
            $host = request()->getHost();
            if (str_contains($host, 'reverhost.com') || str_contains($host, 'hf.space')) {
                URL::forceScheme('https');
            }
        }
    }
}
