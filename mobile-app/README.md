# AI Trading Bot Mobile App

Flutter mobile application for the AI Trading Bot platform.

## Features

- User authentication (login/register)
- Live market data via WebSocket
- Agent votes dashboard
- Trading decisions display
- Auto-trade toggle
- Trade history
- Account management

## Running

```bash
# Install dependencies
flutter pub get

# Run on iOS simulator
flutter run -d ios

# Run on Android emulator
flutter run -d android
```

## Configuration

Update the base URL in `lib/services/auth_service.dart` and `lib/services/websocket_service.dart` to point to your API gateway.

## Building

```bash
# Android
flutter build apk --release

# iOS
flutter build ios --release
```

