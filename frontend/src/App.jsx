import { useState } from 'react'
import Dashboard from './components/Dashboard'
import { ToastProvider } from './components/Toast'

function App() {
    return (
        <ToastProvider>
            <div className="min-h-screen bg-terminal-bg">
                <Dashboard />
            </div>
        </ToastProvider>
    )
}

export default App
