FROM php:8.2-fpm-bookworm

# 1. Install dependensi sistem, Nginx, Supervisor, Python, dan Node.js
RUN apt-get update && apt-get install -y \
    nginx \
    supervisor \
    python3 \
    python3-pip \
    python3-venv \
    nodejs \
    npm \
    git \
    unzip \
    curl \
    libzip-dev \
    libpng-dev \
    libonig-dev \
    libxml2-dev \
    && docker-php-ext-install pdo_mysql mbstring exif pcntl bcmath gd zip \
    && rm -rf /var/lib/apt/lists/*

# 2. Install Composer
COPY --from=composer:latest /usr/bin/composer /usr/bin/composer

# 3. Buat user non-root (wajib di Hugging Face Spaces)
RUN useradd -m -u 1000 user
WORKDIR /app

# 4. Setup Backend (Python + Virtual Environment)
COPY backend/requirements.txt /app/backend/requirements.txt
RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir -r /app/backend/requirements.txt
COPY backend /app/backend

# 5. Setup Frontend (Laravel + Build Vite)
COPY frontend /app/frontend
WORKDIR /app/frontend
RUN composer install --no-dev --optimize-autoloader --no-interaction && \
    npm install && \
    npm run build && \
    cp -n .env.example .env && \
    php artisan key:generate --force

# 6. Salin konfigurasi Nginx & Supervisor
COPY nginx.conf /etc/nginx/nginx.conf
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# 7. Atur kepemilikan folder agar Uvicorn (JSON) & Laravel (storage) bisa menulis file
RUN chown -R user:user /app /var/log/nginx /var/lib/nginx /var/log/supervisor

USER user
EXPOSE 7860

CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]