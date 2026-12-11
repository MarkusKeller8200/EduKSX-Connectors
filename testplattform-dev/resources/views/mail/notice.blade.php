<!DOCTYPE html>
<html lang="de-CH">
<body style="font-family: Inter, system-ui, sans-serif; color: #222222; line-height: 1.5">
<h1 style="font-size: 18px">{{ $title }}</h1>
@foreach ($lines as $line)
<p style="margin: 0 0 8px">{{ $line }}</p>
@endforeach
@if ($link)
<p><a href="{{ $link }}" style="color: #0272ad">In der Testplattform öffnen</a></p>
@endif
<p style="color: #5a6678; font-size: 12px">EduKSX-Connectors · Testplattform DEV – automatische Benachrichtigung.</p>
</body>
</html>
