import './globals.css';
import {ForecastProvider} from '../lib/forecast-context.jsx';
export const metadata={title:'Clima Andino · OPEN-CODE',description:'Explora el pronóstico experimental de la Cordillera Blanca: temperatura, humedad, viento y señales de descenso bajo cero.',icons:{icon:'/icon.svg'}};
export default function RootLayout({children}){return <html lang="es"><body><ForecastProvider>{children}</ForecastProvider></body></html>;}
